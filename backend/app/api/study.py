from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents import diagnostico, seletor
from app.agents import tutor as tutor_agent
from app.auth import require_role
from app.db import get_db
from app.domain.node_state import NodeState
from app.domain.selector import ExplanationVariant, explanation_variant
from app.errors import NotFound
from app.llm.base import TutorTurn
from app.models import User
from app.models.accounts import Role
from app.services import access, content_service, graph_service, learning, placement_service

router = APIRouter(tags=["estudo (aluno)"])
student_only = require_role(Role.ALUNO)


class AnswerIn(BaseModel):
    question_id: str
    response: str
    context: str = "estudo"  # estudo | diagnostico | revisao


class PlacementStartIn(BaseModel):
    rapido: bool = False


class PlacementAnswerIn(BaseModel):
    question_id: str
    response: str


class FlagIn(BaseModel):
    content_item_id: str | None = None
    question_id: str | None = None
    reason: str | None = None


class TutorTurnIn(BaseModel):
    role: Literal["aluno", "tutor"]
    text: str = Field(max_length=2000)


class TutorIn(BaseModel):
    question_id: str
    message: str = Field(min_length=1, max_length=500)
    node_id: str | None = None
    history: list[TutorTurnIn] = Field(default_factory=list, max_length=30)


def _bad_request(exc: ValueError) -> HTTPException:
    return HTTPException(422, detail={"code": "requisicao_invalida", "message": str(exc)})


# --- estudo -------------------------------------------------------------------

@router.get("/api/estudo/proximo")
def next_activity(no: str | None = None, user: User = Depends(student_only), db: Session = Depends(get_db)) -> dict:
    """Próxima atividade: sondagem do diagnóstico > passo da seção de revisão > questão do nó."""
    return seletor.next_activity(db, user.id, no)


@router.post("/api/estudo/responder")
def answer(body: AnswerIn, user: User = Depends(student_only), db: Session = Depends(get_db)) -> dict:
    try:
        return seletor.answer(db, user.id, body.question_id, body.response, body.context)
    except ValueError as exc:
        raise _bad_request(exc) from exc


@router.get("/api/estudo/revisao")
def review(user: User = Depends(student_only), db: Session = Depends(get_db)) -> dict | None:
    access.require_consent(db, user.id)
    session = diagnostico.active(db, user.id)
    return diagnostico.summary(db, session) if session else None


@router.get("/api/estudo/nos/{node_id}")
def node_page(node_id: str, variante: str | None = None, user: User = Depends(student_only),
              db: Session = Depends(get_db)) -> dict:
    """Página do nó: estado do aluno, explicação (variante escolhida pelo seletor), exemplo e pré-requisitos."""
    access.require_consent(db, user.id)
    lg = graph_service.load(db)
    if node_id not in lg.nodes:
        raise NotFound(f"habilidade não encontrada: {node_id}")
    evs = learning.evaluations(db, user.id)
    masteries = learning.masteries(db, user.id)
    states = learning.load_states(db, user.id)
    ev = evs[node_id]
    variant = variante or explanation_variant(masteries[node_id], ev.state).value
    if variant not in {v.value for v in ExplanationVariant}:
        raise _bad_request(ValueError(f"variante inválida: {variant}"))
    st = states.get(node_id)
    return {
        **graph_service.node_dict(lg, node_id),
        "chapter": lg.graph.chapter_of(node_id).title,
        "mastery": round(masteries[node_id], 4),
        "state": ev.state.value,
        "provisional": ev.provisional,
        "confidence": st.confidence if st else "normal",
        "attempts": st.attempts if st else 0,
        "prerequisite_status": [
            {"id": p, "title": lg.nodes[p].title, "mastery": round(masteries[p], 4), "state": evs[p].state.value,
             "chapter": lg.graph.chapter_of(p).title}
            for p in lg.graph.prerequisites(node_id)
        ],
        "explanation": content_service.explanation(db, node_id, variant),
        "example": content_service.worked_example(db, node_id),
        "variants": [v.value for v in ExplanationVariant],
        "can_practice": ev.state != NodeState.BLOQUEADO,
    }


# --- conteúdo -----------------------------------------------------------------

@router.get("/api/conteudo/{node_id}/explicacao")
def explanation(node_id: str, variante: str = "padrao", user: User = Depends(student_only),
                db: Session = Depends(get_db)) -> dict:
    try:
        return content_service.explanation(db, node_id, variante)
    except ValueError as exc:
        raise _bad_request(exc) from exc


@router.post("/api/conteudo/sinalizar", status_code=201)
def flag(body: FlagIn, user: User = Depends(require_role(Role.ALUNO, Role.RESPONSAVEL, Role.PROFESSOR)),
         db: Session = Depends(get_db)) -> dict:
    """Botão "isto parece errado": vai para a fila de revisão dos educadores."""
    try:
        return content_service.flag(db, user.id, body.content_item_id, body.question_id, body.reason)
    except ValueError as exc:
        raise _bad_request(exc) from exc


# --- nivelamento --------------------------------------------------------------

@router.post("/api/nivelamento/iniciar")
def placement_start(body: PlacementStartIn, user: User = Depends(student_only), db: Session = Depends(get_db)) -> dict:
    try:
        session = placement_service.start(db, user.id, body.rapido)
    except ValueError as exc:
        raise _bad_request(exc) from exc
    return placement_service.state(db, session)


@router.get("/api/nivelamento/atual")
def placement_current(user: User = Depends(student_only), db: Session = Depends(get_db)) -> dict | None:
    access.require_consent(db, user.id)
    session = placement_service.current(db, user.id)
    return placement_service.state(db, session) if session else None


@router.post("/api/nivelamento/responder")
def placement_answer(body: PlacementAnswerIn, user: User = Depends(student_only), db: Session = Depends(get_db)) -> dict:
    try:
        return placement_service.answer(db, user.id, body.question_id, body.response)
    except ValueError as exc:
        raise _bad_request(exc) from exc


# --- tira-dúvidas pós-erro -------------------------------------------------------

@router.post("/api/tutor")
def tutor(body: TutorIn, user: User = Depends(student_only), db: Session = Depends(get_db)) -> dict:
    """Tira-dúvidas com IA sobre uma questão que o aluno acabou de errar (ver agents/tutor.py)."""
    message = body.message.strip()
    if not message:
        raise _bad_request(ValueError("escreva a sua dúvida"))
    history = [TutorTurn(t.role, t.text) for t in body.history]
    try:
        return tutor_agent.reply(db, user.id, body.question_id, message, history, body.node_id)
    except tutor_agent.TutorDisabled as exc:
        raise HTTPException(501, detail={"code": "tutor_indisponivel",
                                         "message": "O tira-dúvidas está desligado neste momento."}) from exc
    except ValueError as exc:
        raise _bad_request(exc) from exc
