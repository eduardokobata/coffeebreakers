"""Geração de rascunhos de questões com LLM, para a curadoria (seção 5 do design).

Fluxo:
1. O professor pede N questões para uma habilidade (opcionalmente num nível).
2. O LLM escreve enunciado, alternativas, gabarito sugerido e resolução.
3. O código verifica cada rascunho (formato, contas, gabarito, repetição).
   - passou  -> "em_revisao": aparece para o educador decidir;
   - falhou  -> "reprovada_verificacao": fica registrada com o motivo, sem ir à fila.
4. O educador aprova (vira "aprovado" e entra na seleção) ou rejeita com justificativa.

Nenhum rascunho é mostrado nem corrigido para aluno antes da aprovação: a seleção
(`questions.pick`), a cobertura e a correção só aceitam status "aprovado".
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.domain.question_check import check_draft, normalize_stem
from app.errors import NotFound
from app.llm import LLMUnavailable, get_provider
from app.models import Question, QuestionReview, QuestionSkill, User
from app.models.base import new_id, utcnow
from app.services import content_service, graph_service

PENDING = "em_revisao"
AUTO_REJECTED = "reprovada_verificacao"
REJECTED = "rejeitada"
APPROVED = "aprovado"
GENERATED_STATUSES = (PENDING, AUTO_REJECTED, REJECTED, APPROVED)
MAX_EXAMPLES = 5


class GenerationError(ValueError):
    pass


class GenerationUnavailable(RuntimeError):
    """O provedor de LLM não respondeu; nada foi criado."""


def _node_questions(db: Session, node_id: str) -> list[Question]:
    return list(db.scalars(select(Question).join(QuestionSkill).where(QuestionSkill.node_id == node_id)).unique().all())


def _generated_by(provider) -> str:
    model = getattr(provider, "last_model", None) or getattr(provider, "model", None)
    return f"llm:{provider.name}" + (f":{model}" if model else "")


def _dict(db: Session, q: Question, review: QuestionReview) -> dict:
    lg = graph_service.load(db)
    node_id = min(q.skills, key=lambda s: s.position).node_id
    return {
        "id": q.id, "stem": q.stem, "kind": q.kind, "options": q.options, "answer": q.answer,
        "solution": q.solution, "difficulty": q.difficulty, "status": q.status, "source": q.source,
        "node": {"id": node_id, "title": lg.nodes[node_id].title},
        "generated_by": review.generated_by, "problems": review.problems or [],
        "review_note": review.review_note, "created_at": review.created_at.isoformat(),
        "can_decide": q.status == PENDING,
    }


def generate(db: Session, requester: User, node_id: str, count: int, difficulty: int | None = None) -> dict:
    lg = graph_service.load(db)
    if node_id not in lg.nodes:
        raise NotFound("habilidade não encontrada")
    limit = get_settings().question_gen_max
    if not 1 <= count <= limit:
        raise GenerationError(f"peça de 1 a {limit} questões por vez")
    if difficulty is not None and not 1 <= difficulty <= 5:
        raise GenerationError("o nível deve ir de 1 a 5")

    existing = _node_questions(db, node_id)
    approved_first = sorted(existing, key=lambda q: (q.status != APPROVED, q.difficulty))
    examples = [q.stem for q in approved_first[:MAX_EXAMPLES]]
    seen = {normalize_stem(q.stem) for q in db.scalars(select(Question)).all()}

    provider = get_provider()
    try:
        drafts = provider.generate_questions(content_service.node_context(db, node_id), count, difficulty, examples)
    except LLMUnavailable as exc:
        raise GenerationUnavailable(str(exc)) from exc
    by = _generated_by(provider)

    created: list[tuple[Question, QuestionReview]] = []
    for draft in drafts[:count]:
        check = check_draft(draft, seen)
        seen.add(normalize_stem(check.draft.stem))
        d = check.draft
        q = Question(
            id=f"GEN-{new_id()}", stem=d.stem,
            kind=d.kind if d.kind in ("multipla_escolha", "numerica") else "numerica",
            options=list(d.options) if d.options else None, answer=d.answer[:200], solution=d.solution,
            difficulty=min(5, max(1, d.difficulty)) if isinstance(d.difficulty, int) else 3,
            source=f"Gerado por IA ({by}), em revisão",
            status=PENDING if check.ok else AUTO_REJECTED,
        )
        q.skills = [QuestionSkill(node_id=node_id, weight=1, position=0)]
        review = QuestionReview(question_id=q.id, generated_by=by, requested_by=requester.id, problems=check.problems)
        db.add(q)
        db.add(review)
        created.append((q, review))
    db.commit()
    items = [_dict(db, q, r) for q, r in created]
    return {
        "provider": by,
        "requested": count,
        "in_review": sum(1 for i in items if i["status"] == PENDING),
        "auto_rejected": sum(1 for i in items if i["status"] == AUTO_REJECTED),
        "items": items,
    }


def list_generated(db: Session, status: str | None = None) -> list[dict]:
    if status is not None and status not in GENERATED_STATUSES:
        raise GenerationError("status desconhecido")
    rows = db.execute(
        select(Question, QuestionReview).join(QuestionReview, QuestionReview.question_id == Question.id)
        .order_by(QuestionReview.created_at.desc())
    ).all()
    order = {PENDING: 0, AUTO_REJECTED: 1, APPROVED: 2, REJECTED: 3}
    out = [_dict(db, q, r) for q, r in rows if status is None or q.status == status]
    return sorted(out, key=lambda i: order[i["status"]])  # sort estável: mais novas primeiro dentro do status


def decide(db: Session, reviewer: User, question_id: str, status: str, note: str | None) -> dict:
    q = db.get(Question, question_id)
    review = db.get(QuestionReview, question_id)
    if q is None or review is None:
        raise NotFound("questão gerada não encontrada")
    if q.status != PENDING:
        raise GenerationError("só questões em revisão podem ser decididas")
    status = {"aprovada": APPROVED, "rejeitado": REJECTED}.get(status, status)
    if status == APPROVED:
        q.status = APPROVED
        q.source = f"Gerado por IA ({review.generated_by}) e validado por educador"
        review.review_note = (note or "").strip() or None
    elif status == REJECTED:
        if not note or len(note.strip()) < 10:
            raise GenerationError("escreva uma justificativa (pelo menos 10 caracteres)")
        q.status = REJECTED
        review.review_note = note.strip()
    else:
        raise GenerationError("status deve ser aprovado ou rejeitada")
    review.reviewed_by, review.reviewed_at = reviewer.id, utcnow()
    db.commit()
    return _dict(db, q, review)
