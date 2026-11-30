"""Teste de nivelamento persistido. O estado é reconstruído por replay das respostas."""

from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.domain.answers import is_correct
from app.domain.node_state import is_completed
from app.domain.placement import Placement, PlacementConfig
from app.errors import NotFound
from app.models import AnswerEvent, PlacementSession, Question, StudentProfile
from app.models.base import utcnow
from app.services import access, gamification_service, graph_service, learning, questions

PLACEMENT_DIFFICULTY = 3


def current(db: Session, student_id: str) -> PlacementSession | None:
    return db.scalar(
        select(PlacementSession)
        .where(PlacementSession.student_id == student_id)
        .order_by(PlacementSession.started_at.desc())
    )


def _domain(db: Session, session: PlacementSession) -> Placement:
    lg = graph_service.load(db)
    profile = db.get(StudentProfile, session.student_id)
    pl = Placement(lg.graph, profile.grade, PlacementConfig(session.total, quick=session.quick))
    for node_id, question_id, correct in session.answers:
        assert pl.next_node() == node_id, "replay do nivelamento divergiu"
        if question_id is None:  # nó pulado por falta de questão compatível com o canal
            pl.skip(node_id)
        else:
            pl.record(node_id, correct)
    return pl


def _answered(session: PlacementSession) -> list:
    return [entry for entry in session.answers if entry[1] is not None]


def start(db: Session, student_id: str, quick: bool) -> PlacementSession:
    access.require_consent(db, student_id)
    existing = current(db, student_id)
    if existing and existing.status == "em_andamento":
        return existing
    profile = db.get(StudentProfile, student_id)
    if profile.placement_status == "concluido":
        raise ValueError("o nivelamento já foi feito; as aulas é que refinam o domínio agora")
    settings = get_settings()
    total = settings.placement_quick_total if quick else settings.placement_total
    PlacementConfig(total, quick=quick)  # valida 30..40 fora do modo rápido
    session = PlacementSession(student_id=student_id, total=total, quick=quick, answers=[])
    profile.placement_status = "em_andamento"
    db.add(session)
    db.commit()
    return session


def state(db: Session, session: PlacementSession, multiple_choice_only: bool = False) -> dict:
    pl = _domain(db, session)
    question, node_id = None, None
    if session.status == "em_andamento":
        question, node_id = _next_question(db, session, pl, multiple_choice_only)
    out = {
        "id": session.id,
        "status": session.status,
        "total": session.total,
        "quick": session.quick,
        "answered": len(_answered(session)),
        "question": None,
    }
    if question is not None:
        out["question"] = questions.question_dict(db, question)
        out["node"] = {"id": node_id, "title": graph_service.load(db).nodes[node_id].title}
    return out


def _next_question(db: Session, session: PlacementSession, pl: Placement,
                   multiple_choice_only: bool) -> tuple[Question | None, str | None]:
    """Questão do próximo nó; pula (e persiste o pulo) nós sem questão no formato pedido.

    O WhatsApp só aceita múltipla escolha e alguns nós só têm questões abertas: sem o
    pulo, o nivelamento ficaria preso nesse nó para sempre.
    """
    asked = {qid for _, qid, _ in session.answers if qid}
    skipped = False
    while (node_id := pl.next_node()) is not None:
        try:
            question = questions.pick(db, session.student_id, node_id, PLACEMENT_DIFFICULTY, exclude=asked,
                                      primary_only=True, multiple_choice_only=multiple_choice_only)
        except NotFound:
            pl.skip(node_id)
            session.answers = [*session.answers, [node_id, None, None]]
            skipped = True
            continue
        if skipped:
            db.commit()
        return question, node_id
    # Os nós restantes eram incompatíveis com o canal: encerra com o que já foi respondido.
    finish(db, session, pl)
    db.commit()
    return None, None


def answer(db: Session, student_id: str, question_id: str, response: str, multiple_choice_only: bool = False) -> dict:
    access.require_consent(db, student_id)
    session = current(db, student_id)
    if session is None or session.status != "em_andamento":
        raise NotFound("nenhum nivelamento em andamento")
    pl = _domain(db, session)
    node_id = pl.next_node()
    question = db.get(Question, question_id)
    if question is None or node_id not in {s.node_id for s in question.skills}:
        raise ValueError("esta não é a questão atual do nivelamento")
    correct = is_correct(question.kind, question.answer, response)
    pl.record(node_id, correct)
    session.answers = [*session.answers, [node_id, question_id, correct]]
    # Avaliação inicial: registra a resposta, mas o BKT só recebe as estimativas no fim.
    db.add(AnswerEvent(student_id=student_id, question_id=question_id, context="nivelamento", response=response,
                       correct=correct, nodes=[[node_id, 1]]))
    result = {"correct": correct}
    if pl.next_node() is None:
        result["summary"] = finish(db, session, pl)
    db.commit()
    return {**result, "state": state(db, session, multiple_choice_only=multiple_choice_only)}


def finish(db: Session, session: PlacementSession, pl: Placement) -> dict:
    lg = graph_service.load(db)
    evaluations = learning.apply_placement(db, session.student_id, pl.estimates(lg.params))
    session.status = "concluido"
    session.finished_at = utcnow()
    db.get(StudentProfile, session.student_id).placement_status = "concluido"
    done = Counter(lg.graph.discipline_of(n) for n, ev in evaluations.items() if is_completed(ev.state))
    extra = gamification_service.after_activity(db, session.student_id, "nivelamento", "concluiu",
                                                {"respostas": len(_answered(session))}, session.finished_at)
    return {
        **extra,
        "answered": len(_answered(session)),
        "correct": sum(1 for *_, c in session.answers if c),
        "provisionally_completed": dict(done),
        "message": "Pronto! Sua trilha foi montada. Os nós marcados como concluídos ainda serão confirmados nas aulas.",
    }
