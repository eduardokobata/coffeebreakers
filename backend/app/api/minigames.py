from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import current_user, require_role
from app.db import get_db
from app.domain.minigames import TemplateError
from app.models import User
from app.models.accounts import Role
from app.services import access, gamification_service, minigame_service

router = APIRouter(tags=["minijogos e conquistas"])
student_only = require_role(Role.ALUNO)


class StartIn(BaseModel):
    template_id: str
    mode: str
    node_id: str


class GuessIn(BaseModel):
    guess: str


class FinishIn(BaseModel):
    submission: dict = {}


class ChallengeIn(BaseModel):
    response: str


class AvatarIn(BaseModel):
    avatar: str


def _invalid(exc: ValueError) -> HTTPException:
    return HTTPException(422, detail={"code": "requisicao_invalida", "message": str(exc)})


@router.get("/api/minijogos")
def catalog(user: User = Depends(student_only), db: Session = Depends(get_db)) -> list[dict]:
    return minigame_service.catalog(db, user.id)


@router.post("/api/minijogos/iniciar")
def start(body: StartIn, user: User = Depends(student_only), db: Session = Depends(get_db)) -> dict:
    try:
        return minigame_service.start(db, user.id, body.template_id, body.mode, body.node_id)
    except (ValueError, TemplateError) as exc:
        raise _invalid(exc) from exc


@router.post("/api/minijogos/{session_id}/palpite")
def guess(session_id: str, body: GuessIn, user: User = Depends(student_only), db: Session = Depends(get_db)) -> dict:
    try:
        return minigame_service.guess(db, user.id, session_id, body.guess)
    except ValueError as exc:
        raise _invalid(exc) from exc


@router.post("/api/minijogos/{session_id}/finalizar")
def finish(session_id: str, body: FinishIn, user: User = Depends(student_only), db: Session = Depends(get_db)) -> dict:
    try:
        return minigame_service.finish(db, user.id, session_id, body.submission)
    except ValueError as exc:
        raise _invalid(exc) from exc


@router.post("/api/minijogos/{session_id}/desafio")
def challenge(session_id: str, body: ChallengeIn, user: User = Depends(student_only), db: Session = Depends(get_db)) -> dict:
    try:
        return minigame_service.challenge(db, user.id, session_id, body.response)
    except ValueError as exc:
        raise _invalid(exc) from exc


@router.get("/api/alunos/{student_id}/conquistas")
def achievements(student_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    access.ensure_can_view(db, user, student_id)
    access.require_consent(db, student_id)
    return gamification_service.achievements(db, student_id)


@router.put("/api/alunos/eu/avatar")
def set_avatar(body: AvatarIn, user: User = Depends(student_only), db: Session = Depends(get_db)) -> dict:
    access.require_consent(db, user.id)
    try:
        return gamification_service.set_avatar(db, user.id, body.avatar)
    except ValueError as exc:
        raise _invalid(exc) from exc


@router.get("/api/estudo/limites")
def limits(user: User = Depends(student_only), db: Session = Depends(get_db)) -> dict:
    """Ganchos de limite de uso (teto diário e lembrete de pausa). Desligados por padrão na PoC."""
    access.require_consent(db, user.id)
    return gamification_service.limits(db, user.id).__dict__
