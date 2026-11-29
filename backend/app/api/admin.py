from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.serializers import student_summary, user_dict
from app.auth import require_role
from app.db import get_db
from app.domain.consent import check_enrollment
from app.errors import NotFound
from app.models import ClassMembership, SchoolClass, StudentProfile, User
from app.models.accounts import Role
from app.services import access

router = APIRouter(prefix="/api/admin", tags=["administração da escola"])
admin_only = require_role(Role.ADMIN_ESCOLA)


class ClassIn(BaseModel):
    name: str = Field(min_length=1)
    grade: int = Field(ge=6, le=9)
    teacher_id: str | None = None


class MemberIn(BaseModel):
    student_email: str


def _class(db: Session, admin: User, class_id: str) -> SchoolClass:
    cls = db.get(SchoolClass, class_id)
    if cls is None or cls.school_id != admin.school_id:
        raise NotFound("turma não encontrada")
    return cls


def class_dict(db: Session, cls: SchoolClass) -> dict:
    teacher = db.get(User, cls.teacher_id) if cls.teacher_id else None
    members = [student_summary(db, db.get(StudentProfile, m.student_id)) for m in cls.members]
    return {
        "id": cls.id, "name": cls.name, "grade": cls.grade, "max_size": cls.max_size,
        "teacher": user_dict(teacher) if teacher else None,
        "members": sorted(members, key=lambda m: m["name"]),
    }


@router.get("/turmas")
def classes(user: User = Depends(admin_only), db: Session = Depends(get_db)) -> list[dict]:
    rows = db.scalars(select(SchoolClass).where(SchoolClass.school_id == user.school_id)).all()
    return [class_dict(db, c) for c in rows]


@router.get("/professores")
def teachers(user: User = Depends(admin_only), db: Session = Depends(get_db)) -> list[dict]:
    rows = db.scalars(select(User).where(User.school_id == user.school_id, User.role == Role.PROFESSOR)).all()
    return [user_dict(u) for u in rows]


@router.post("/turmas", status_code=201)
def create_class(body: ClassIn, user: User = Depends(admin_only), db: Session = Depends(get_db)) -> dict:
    cls = SchoolClass(school_id=user.school_id, name=body.name, grade=body.grade, teacher_id=body.teacher_id)
    db.add(cls)
    db.commit()
    return class_dict(db, cls)


@router.post("/turmas/{class_id}/alunos", status_code=201)
def add_member(class_id: str, body: MemberIn, user: User = Depends(admin_only), db: Session = Depends(get_db)) -> dict:
    """O administrador adiciona o aluno à lista (sem códigos de entrada). Exige consentimento do responsável."""
    cls = _class(db, user, class_id)
    student = db.scalar(select(User).where(User.email == body.student_email.strip().lower(), User.role == Role.ALUNO))
    if student is None:
        raise NotFound("aluno não encontrado; a família precisa criar a conta da criança primeiro")
    check_enrollment(student.id, access.has_consent(db, student.id), [m.student_id for m in cls.members], cls.max_size)
    student.school_id = student.school_id or user.school_id
    db.add(ClassMembership(class_id=cls.id, student_id=student.id, added_by=user.id))
    db.commit()
    db.refresh(cls)
    return class_dict(db, cls)


@router.delete("/turmas/{class_id}/alunos/{student_id}")
def remove_member(class_id: str, student_id: str, user: User = Depends(admin_only), db: Session = Depends(get_db)) -> dict:
    cls = _class(db, user, class_id)
    membership = db.scalar(
        select(ClassMembership).where(ClassMembership.class_id == cls.id, ClassMembership.student_id == student_id)
    )
    if membership is None:
        raise NotFound("o aluno não está nesta turma")
    db.delete(membership)
    db.commit()
    db.refresh(cls)
    return class_dict(db, cls)
