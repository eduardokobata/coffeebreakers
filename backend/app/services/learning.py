"""Estado do aluno no banco <-> domínio (BKT + estados dos nós).

Todo tratamento de dados da criança passa pelo portão de consentimento.
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.bkt import Confidence, EvidenceSource, MasteryEstimate, apply_answer
from app.domain.node_state import NodeEvaluation, NodeProgress, evaluate_all
from app.domain.weights import SkillTag
from app.models import AnswerEvent, MasterySnapshot, Question, StudentNodeState
from app.models.base import utcnow
from app.services import access, graph_service


@dataclass
class AnswerOutcome:
    event: AnswerEvent
    correct: bool
    mastery_before: dict[str, float]
    mastery_after: dict[str, float]
    evaluations: dict[str, NodeEvaluation]


def load_states(db: Session, student_id: str) -> dict[str, StudentNodeState]:
    db.flush()  # a sessão usa autoflush=False; garante que linhas novas apareçam na consulta
    rows = db.scalars(select(StudentNodeState).where(StudentNodeState.student_id == student_id)).all()
    return {r.node_id: r for r in rows}


def masteries(db: Session, student_id: str) -> dict[str, float]:
    lg = graph_service.load(db)
    states = load_states(db, student_id)
    return {n: states[n].mastery if n in states else lg.params[n].p_init for n in lg.graph.nodes}


def _progress(states: dict[str, StudentNodeState]) -> dict[str, NodeProgress]:
    return {
        n: NodeProgress(s.mastery, s.attempts, s.ever_completed, s.unlocked, s.provisional)
        for n, s in states.items()
    }


def evaluations(db: Session, student_id: str) -> dict[str, NodeEvaluation]:
    lg = graph_service.load(db)
    states = load_states(db, student_id)
    defaults = {n: p.p_init for n, p in lg.params.items()}
    return evaluate_all(lg.graph, _progress(states), defaults)


def _get_or_create(db: Session, states: dict, student_id: str, node_id: str, p_init: float) -> StudentNodeState:
    if node_id not in states:
        states[node_id] = StudentNodeState(
            student_id=student_id, node_id=node_id, mastery=p_init, confidence="normal",
            observations=0, attempts=0, ever_completed=False, unlocked=False, provisional=False,
        )
        db.add(states[node_id])
    return states[node_id]


def refresh_flags(db: Session, student_id: str, states: dict[str, StudentNodeState] | None = None) -> dict[str, NodeEvaluation]:
    """Reavalia os estados e persiste as flags da camada pessoal (liberado, já concluído)."""
    lg = graph_service.load(db)
    states = states if states is not None else load_states(db, student_id)
    evs = evaluate_all(lg.graph, _progress(states), {n: p.p_init for n, p in lg.params.items()})
    for node_id, ev in evs.items():
        st = states.get(node_id)
        if st is None and not ev.unlocked:
            continue
        st = _get_or_create(db, states, student_id, node_id, lg.params[node_id].p_init)
        st.unlocked = ev.unlocked
        st.ever_completed = ev.ever_completed
        st.provisional = ev.provisional
    return evs


def record_answer(
    db: Session,
    student_id: str,
    question: Question,
    correct: bool,
    context: str,
    response: str | None = None,
    at: datetime | None = None,
    source: EvidenceSource = EvidenceSource.QUESTAO,
) -> AnswerOutcome:
    lg = graph_service.load(db)
    tags = [SkillTag(s.node_id, s.weight) for s in sorted(question.skills, key=lambda s: s.position)]
    return record_tagged_answer(db, student_id, tags, correct, context, question.id, response, at, source, lg)


def record_tagged_answer(
    db: Session,
    student_id: str,
    tags: list[SkillTag],
    correct: bool,
    context: str,
    question_id: str | None = None,
    response: str | None = None,
    at: datetime | None = None,
    source: EvidenceSource = EvidenceSource.QUESTAO,
    lg: graph_service.LoadedGraph | None = None,
    homework_item_id: str | None = None,
) -> AnswerOutcome:
    """Atualiza o BKT de cada habilidade marcada (pesos normalizados) e registra o evento."""
    access.require_consent(db, student_id)
    lg = lg or graph_service.load(db)
    states = load_states(db, student_id)
    estimates = {
        n: MasteryEstimate(s.mastery, Confidence(s.confidence), s.observations, s.provisional)
        for n, s in states.items()
    }
    before = {t.node_id: estimates[t.node_id].p if t.node_id in estimates else lg.params[t.node_id].p_init for t in tags}
    updated = apply_answer(estimates, tags, correct, lg.params, source)
    for node_id, est in updated.items():
        st = _get_or_create(db, states, student_id, node_id, lg.params[node_id].p_init)
        st.mastery = est.p
        st.confidence = est.confidence.value
        st.observations = est.observations
        st.provisional = est.provisional
        st.attempts += 1
        st.source = "aulas"
        if at:
            st.updated_at = at
    evs = refresh_flags(db, student_id, states)
    after = {n: e.p for n, e in updated.items()}
    event = AnswerEvent(
        student_id=student_id,
        question_id=question_id,
        homework_item_id=homework_item_id,
        context=context,
        response=response,
        correct=correct,
        nodes=[[t.node_id, t.weight] for t in tags],
        mastery_before=before,
        mastery_after=after,
        answered_at=at or utcnow(),
    )
    db.add(event)
    db.flush()
    return AnswerOutcome(event, correct, before, after, evs)


def apply_placement(db: Session, student_id: str, estimates: dict[str, MasteryEstimate]) -> dict[str, NodeEvaluation]:
    access.require_consent(db, student_id)
    lg = graph_service.load(db)
    states = load_states(db, student_id)
    for node_id, est in estimates.items():
        st = _get_or_create(db, states, student_id, node_id, lg.params[node_id].p_init)
        st.mastery = est.p
        st.confidence = est.confidence.value
        st.observations = 0
        st.provisional = est.provisional
        st.source = "nivelamento"
    return refresh_flags(db, student_id, states)


def chapter_masteries(db: Session, student_id: str) -> dict[str, float]:
    lg = graph_service.load(db)
    m = masteries(db, student_id)
    by_chapter: dict[str, list[float]] = defaultdict(list)
    for node_id, value in m.items():
        by_chapter[lg.graph.chapter_of(node_id).id].append(value)
    return {ch: sum(v) / len(v) for ch, v in by_chapter.items()}


def snapshot(db: Session, student_id: str, day: date) -> None:
    for chapter_id, value in chapter_masteries(db, student_id).items():
        row = db.get(MasterySnapshot, (student_id, chapter_id, day))
        if row:
            row.mastery = value
        else:
            db.add(MasterySnapshot(student_id=student_id, chapter_id=chapter_id, day=day, mastery=value))
