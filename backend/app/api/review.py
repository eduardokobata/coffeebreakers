from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.agents import mantenedor
from app.auth import require_role
from app.db import get_db
from app.models import User
from app.models.accounts import Role
from app.services import question_generation, review_service
from app.services.question_generation import GenerationError, GenerationUnavailable
from app.services.review_service import ReviewError

router = APIRouter(prefix="/api/revisao", tags=["revisão de conteúdo (professores)"])
# Revisão de conteúdo, vínculos e minijogos é atribuição do professor.
reviewer_only = require_role(Role.PROFESSOR)


class NoteIn(BaseModel):
    justificativa: str | None = None


class DecisionIn(BaseModel):
    status: str
    justificativa: str | None = None


class GenerateQuestionsIn(BaseModel):
    no: str
    quantidade: int = 3
    dificuldade: int | None = None


def _run(fn, *args):
    try:
        return fn(*args)
    except (ReviewError, GenerationError) as exc:
        raise HTTPException(422, detail={"code": "revisao_invalida", "message": str(exc)}) from exc
    except GenerationUnavailable as exc:
        raise HTTPException(503, detail={"code": "llm_indisponivel",
                                         "message": f"O provedor de IA não respondeu: {exc}. Tente de novo."}) from exc


@router.get("/fila")
def queue(user: User = Depends(reviewer_only), db: Session = Depends(get_db)) -> dict:
    """Itens gerados sem validação e itens sinalizados; os mais sinalizados e usados primeiro."""
    return review_service.queue(db)


@router.post("/conteudo/{item_id}/validar")
def validate(item_id: str, user: User = Depends(reviewer_only), db: Session = Depends(get_db)) -> dict:
    return _run(review_service.validate_content, db, user, item_id)


@router.post("/conteudo/{item_id}/rejeitar")
def reject(item_id: str, body: NoteIn, user: User = Depends(reviewer_only), db: Session = Depends(get_db)) -> dict:
    return _run(review_service.reject_content, db, user, item_id, body.justificativa)


@router.post("/sinalizacoes/{flag_id}/resolver")
def resolve(flag_id: str, body: NoteIn, user: User = Depends(reviewer_only), db: Session = Depends(get_db)) -> dict:
    return _run(review_service.resolve_flag, db, user, flag_id, body.justificativa)


@router.post("/questoes/{question_id}/suspender")
def suspend(question_id: str, body: NoteIn, user: User = Depends(reviewer_only), db: Session = Depends(get_db)) -> dict:
    return _run(review_service.suspend_question, db, user, question_id, body.justificativa)


@router.post("/questoes/gerar")
def generate_questions(body: GenerateQuestionsIn, user: User = Depends(reviewer_only),
                       db: Session = Depends(get_db)) -> dict:
    """Rascunhos de questões pelo LLM. Passam pela verificação por código e esperam a decisão do educador."""
    return _run(question_generation.generate, db, user, body.no, body.quantidade, body.dificuldade)


@router.get("/questoes/geradas")
def generated_questions(status: str | None = None, user: User = Depends(reviewer_only),
                        db: Session = Depends(get_db)) -> list[dict]:
    return _run(question_generation.list_generated, db, status)


@router.post("/questoes/geradas/{question_id}/decidir")
def decide_generated(question_id: str, body: DecisionIn, user: User = Depends(reviewer_only),
                     db: Session = Depends(get_db)) -> dict:
    """Aprovar coloca a questão no banco (status "aprovado"); rejeitar exige justificativa."""
    return _run(question_generation.decide, db, user, question_id, body.status, body.justificativa)


@router.post("/minijogos/{variant_id}/decidir")
def decide_variant(variant_id: str, body: DecisionIn, user: User = Depends(reviewer_only),
                   db: Session = Depends(get_db)) -> dict:
    return _run(review_service.decide_variant, db, user, variant_id, body.status == "aprovado", body.justificativa)


@router.get("/pacotes")
def packages(user: User = Depends(reviewer_only), db: Session = Depends(get_db)) -> list[dict]:
    return review_service.packages(db)


@router.post("/pacotes/{node_id}/decidir")
def decide_package(node_id: str, body: DecisionIn, user: User = Depends(reviewer_only),
                   db: Session = Depends(get_db)) -> dict:
    """Aprovação do pacote de conteúdo do nó; rejeição exige justificativa por escrito."""
    return _run(review_service.decide_package, db, user, node_id, body.status, body.justificativa)


@router.get("/propostas")
def proposals(user: User = Depends(reviewer_only), db: Session = Depends(get_db)) -> list[dict]:
    return review_service.proposals(db)


@router.post("/propostas/gerar")
def generate_proposals(user: User = Depends(reviewer_only), db: Session = Depends(get_db)) -> dict:
    """Roda o mantenedor do grafo (padrões dos diagnósticos + LLM). Nada é aplicado ao grafo-base."""
    return mantenedor.run_proposals(db)


@router.post("/propostas/{proposal_id}/decidir")
def decide_proposal(proposal_id: str, body: DecisionIn, user: User = Depends(reviewer_only),
                    db: Session = Depends(get_db)) -> dict:
    return _run(review_service.decide_proposal, db, user, proposal_id, body.status, body.justificativa)
