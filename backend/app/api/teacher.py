from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.admin import class_dict, unassigned_students
from app.api.serializers import student_summary
from app.auth import require_role
from app.db import get_db
from app.models import SchoolClass, User
from app.models.accounts import Role
from app.services import accounts, class_report

router = APIRouter(prefix="/api/professor", tags=["professor"])
teacher_only = require_role(Role.PROFESSOR)


@router.get("/turmas")
def my_classes(user: User = Depends(teacher_only), db: Session = Depends(get_db)) -> list[dict]:
    rows = db.scalars(select(SchoolClass).where(SchoolClass.teacher_id == user.id)).all()
    return [class_dict(db, c) for c in rows]


class StudentIn(BaseModel):
    name: str
    email: str
    password: str
    grade: int | None = None
    guardian_email: str
    birth_date: str | None = None


@router.get("/alunos")
def students_waiting_for_class(user: User = Depends(teacher_only), db: Session = Depends(get_db)) -> list[dict]:
    """Alunos da escola que ainda não estão em turma (a escola faz a alocação)."""
    return unassigned_students(db, user.school_id)


@router.post("/alunos", status_code=201)
def register_student(body: StudentIn, user: User = Depends(teacher_only), db: Session = Depends(get_db)) -> dict:
    """O professor cadastra o aluno, vinculado a um responsável já cadastrado.

    A conta entra na escola do professor, sem turma e sem consentimento: o responsável
    autoriza no painel dele e a equipe da escola aloca o aluno numa turma.
    """
    profile = accounts.create_student(db, name=body.name, email=body.email, password=body.password,
                                      grade=body.grade, guardian_email=body.guardian_email,
                                      birth_date=body.birth_date, school_id=user.school_id)
    return student_summary(db, profile)


@router.get("/turmas/{class_id}/painel")
def class_dashboard(class_id: str, user: User = Depends(teacher_only), db: Session = Depends(get_db)) -> dict:
    """Mapa de domínio (alunos x capítulos), lacunas da turma em destaque e tarefas."""
    return class_report.class_dashboard(db, user, class_id)
