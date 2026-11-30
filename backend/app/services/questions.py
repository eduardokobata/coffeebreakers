"""Escolha de questões do banco curado para um nó (por nível e ineditismo)."""

from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.selector import QuestionCandidate, choose_question
from app.errors import NotFound
from app.models import AnswerEvent, Question, QuestionSkill
from app.services import graph_service


def question_dict(db: Session, q: Question) -> dict:
    """Questão para o aluno: sem gabarito."""
    lg = graph_service.load(db)
    return {
        "id": q.id,
        "stem": q.stem,
        "kind": q.kind,
        "options": q.options,
        "difficulty": q.difficulty,
        "source": q.source,
        "skills": [
            {"node_id": s.node_id, "title": lg.nodes[s.node_id].title, "weight": s.weight}
            for s in sorted(q.skills, key=lambda s: s.position)
        ],
    }


def times_seen(db: Session, student_id: str) -> Counter:
    rows = db.scalars(
        select(AnswerEvent.question_id).where(AnswerEvent.student_id == student_id, AnswerEvent.question_id.is_not(None))
    ).all()
    return Counter(rows)


def recent_question_ids(db: Session, student_id: str, limit: int) -> set[str]:
    return set(db.scalars(
        select(AnswerEvent.question_id)
        .where(AnswerEvent.student_id == student_id, AnswerEvent.question_id.is_not(None))
        .order_by(AnswerEvent.answered_at.desc())
        .limit(limit)
    ).all())


def recent_results(db: Session, student_id: str, node_id: str, limit: int = 3) -> list[bool]:
    rows = db.execute(
        select(AnswerEvent.nodes, AnswerEvent.correct)
        .where(AnswerEvent.student_id == student_id, AnswerEvent.context != "nivelamento")
        .order_by(AnswerEvent.answered_at.desc())
        .limit(30)
    ).all()
    hits = [correct for nodes, correct in rows if any(n == node_id for n, _ in nodes)]
    return list(reversed(hits[:limit]))


def nodes_with_multiple_choice(db: Session) -> set[str]:
    """Nós com ao menos uma questão aprovada de múltipla escolha (o que canais como o WhatsApp aceitam)."""
    rows = db.scalars(
        select(Question).join(QuestionSkill).where(Question.status == "aprovado", Question.kind == "multipla_escolha")
    ).unique().all()
    return {s.node_id for q in rows if q.options for s in q.skills}


def pick(db: Session, student_id: str, node_id: str, target: int, exclude: set[str] = frozenset(),
         primary_only: bool = False, multiple_choice_only: bool = False) -> Question:
    """Prefere questões em que o nó é a habilidade principal; depois a mais próxima do nível alvo e inédita."""
    rows = db.scalars(
        select(Question).join(QuestionSkill).where(QuestionSkill.node_id == node_id, Question.status == "aprovado")
    ).unique().all()
    if multiple_choice_only:
        rows = [q for q in rows if q.kind == "multipla_escolha" and q.options]
    primary = [q for q in rows if min(q.skills, key=lambda s: s.position).node_id == node_id]
    pool = [q for q in (primary if primary_only or primary else rows) if q.id not in exclude] or primary or rows
    if not pool:
        raise NotFound(f"sem questões para {node_id}")
    seen = times_seen(db, student_id)
    chosen = choose_question([QuestionCandidate(q.id, q.difficulty, seen[q.id]) for q in pool], target)
    return next(q for q in pool if q.id == chosen.id)
