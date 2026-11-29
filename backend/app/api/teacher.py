from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.admin import class_dict
from app.auth import require_role
from app.db import get_db
from app.models import SchoolClass, User
from app.models.accounts import Role
from app.services import class_report

router = APIRouter(prefix="/api/professor", tags=["professor"])
teacher_only = require_role(Role.PROFESSOR)


@router.get("/turmas")
def my_classes(user: User = Depends(teacher_only), db: Session = Depends(get_db)) -> list[dict]:
    rows = db.scalars(select(SchoolClass).where(SchoolClass.teacher_id == user.id)).all()
    return [class_dict(db, c) for c in rows]


@router.get("/turmas/{class_id}/painel")
def class_dashboard(class_id: str, user: User = Depends(teacher_only), db: Session = Depends(get_db)) -> dict:
    """Mapa de domínio (alunos x capítulos), lacunas da turma em destaque e tarefas."""
    return class_report.class_dashboard(db, user, class_id)
