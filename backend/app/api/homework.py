from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth import require_role
from app.db import get_db
from app.models import User
from app.models.accounts import Role
from app.services import homework_service
from app.services.homework_service import HomeworkError

router = APIRouter(tags=["tarefas de casa"])
teacher_only = require_role(Role.PROFESSOR)
student_only = require_role(Role.ALUNO)
MAX_UPLOAD_BYTES = 5 * 1024 * 1024


class SkillIn(BaseModel):
    node_id: str
    weight: int


class ItemIn(BaseModel):
    stem: str
    kind: str
    options: list[str] | None = None
    answer: str | None = None
    difficulty: int = 3
    skills: list[SkillIn] = Field(default_factory=list)


class HomeworkIn(BaseModel):
    title: str
    instructions: str | None = None
    due_date: date | None = None
    class_id: str | None = None
    student_ids: list[str] = Field(default_factory=list)
    items: list[ItemIn]
    source: str = "formulario"
    ocr_text: str | None = None


class AnswerIn(BaseModel):
    response: str


def _invalid(exc: ValueError) -> HTTPException:
    return HTTPException(422, detail={"code": "tarefa_invalida", "message": str(exc)})


@router.get("/api/professor/tarefas")
def teacher_list(user: User = Depends(teacher_only), db: Session = Depends(get_db)) -> list[dict]:
    return homework_service.teacher_list(db, user)


@router.post("/api/professor/tarefas", status_code=201)
def create(body: HomeworkIn, user: User = Depends(teacher_only), db: Session = Depends(get_db)) -> dict:
    """Cria e atribui uma tarefa. O gabarito é sempre do professor; habilidades com peso 1 ou 2."""
    try:
        hw = homework_service.create(
            db, user, title=body.title, instructions=body.instructions, due_date=body.due_date,
            class_id=body.class_id, student_ids=body.student_ids,
            items=[i.model_dump() | {"skills": [s.model_dump() for s in i.skills]} for i in body.items],
            source=body.source if body.source in ("formulario", "upload") else "formulario", ocr_text=body.ocr_text,
        )
    except HomeworkError as exc:
        raise _invalid(exc) from exc
    return homework_service.teacher_detail(db, user, hw.id)


@router.post("/api/professor/tarefas/upload")
async def upload(file: UploadFile = File(...), user: User = Depends(teacher_only)) -> dict:
    """Lê o arquivo (OCR) e separa em questões, SEM gabarito, para o professor confirmar."""
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, detail={"code": "arquivo_grande", "message": "arquivo maior que 5 MB"})
    return homework_service.draft_from_upload(file.filename or "arquivo", data)


@router.get("/api/professor/tarefas/{homework_id}")
def teacher_detail(homework_id: str, user: User = Depends(teacher_only), db: Session = Depends(get_db)) -> dict:
    return homework_service.teacher_detail(db, user, homework_id)


@router.get("/api/aluno/tarefas")
def student_list(user: User = Depends(student_only), db: Session = Depends(get_db)) -> list[dict]:
    return homework_service.student_list(db, user.id)


@router.get("/api/aluno/tarefas/{homework_id}")
def student_detail(homework_id: str, user: User = Depends(student_only), db: Session = Depends(get_db)) -> dict:
    return homework_service.student_detail(db, user.id, homework_id)


@router.post("/api/aluno/tarefas/{homework_id}/itens/{item_id}/responder")
def answer(homework_id: str, item_id: str, body: AnswerIn, user: User = Depends(student_only),
           db: Session = Depends(get_db)) -> dict:
    try:
        return homework_service.answer(db, user.id, homework_id, item_id, body.response)
    except HomeworkError as exc:
        raise _invalid(exc) from exc
