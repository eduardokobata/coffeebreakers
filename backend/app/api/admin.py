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
from app.services import access, accounts

router = APIRouter(prefix="/api/admin", tags=["administração da escola"])
admin_only = require_role(Role.ADMIN_ESCOLA)


class ClassIn(BaseModel):
    name: str = Field(min_length=1)
    grade: int = Field(ge=1, le=9)
    teacher_id: str | None = None


class ClassUpdateIn(BaseModel):
    teacher_id: str | None = None


class MemberIn(BaseModel):
    student_email: str


class TeacherIn(BaseModel):
    name: str
    email: str
    password: str
    birth_date: str | None = None  # AAAA-MM-DD; professor precisa ter 18 anos ou mais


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


def _school_students(db: Session, school_id: str | None) -> list[StudentProfile]:
    return db.scalars(
        select(StudentProfile).join(User, User.id == StudentProfile.user_id)
        .where(User.school_id == school_id, User.role == Role.ALUNO).order_by(User.name)
    ).all()


def _class_names_by_student(db: Session, school_id: str | None) -> dict[str, list[str]]:
    rows = db.execute(
        select(ClassMembership.student_id, SchoolClass.name)
        .join(SchoolClass, SchoolClass.id == ClassMembership.class_id)
        .where(SchoolClass.school_id == school_id)
    ).all()
    out: dict[str, list[str]] = {}
    for student_id, name in rows:
        out.setdefault(student_id, []).append(name)
    return out


def unassigned_students(db: Session, school_id: str | None) -> list[dict]:
    if school_id is None:
        return []
    in_class = _class_names_by_student(db, school_id)
    return [student_summary(db, p) for p in _school_students(db, school_id) if p.user_id not in in_class]


def _check_teacher(db: Session, admin: User, teacher_id: str | None) -> None:
    if teacher_id is None:
        return
    teacher = db.get(User, teacher_id)
    if teacher is None or teacher.role != Role.PROFESSOR or teacher.school_id != admin.school_id:
        raise NotFound("professor não encontrado nesta escola")


@router.get("/alunos")
def school_students(user: User = Depends(admin_only), db: Session = Depends(get_db)) -> list[dict]:
    """Alunos da escola com responsável, autorização e turmas, para a alocação."""
    classes = _class_names_by_student(db, user.school_id)
    return [{**student_summary(db, p), "classes": sorted(classes.get(p.user_id, []))}
            for p in _school_students(db, user.school_id)]


@router.post("/professores", status_code=201)
def create_teacher(body: TeacherIn, user: User = Depends(admin_only), db: Session = Depends(get_db)) -> dict:
    """A equipe cria a conta do professor na escola; a senha inicial é repassada a ele."""
    teacher = accounts.create_user(db, name=body.name, email=body.email, password=body.password,
                                   role=Role.PROFESSOR, birth_date=body.birth_date,
                                   school_id=user.school_id)
    return user_dict(teacher)


@router.patch("/turmas/{class_id}")
def update_class(class_id: str, body: ClassUpdateIn, user: User = Depends(admin_only),
                 db: Session = Depends(get_db)) -> dict:
    cls = _class(db, user, class_id)
    _check_teacher(db, user, body.teacher_id)
    cls.teacher_id = body.teacher_id
    db.commit()
    return class_dict(db, cls)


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
    _check_teacher(db, user, body.teacher_id)
    cls = SchoolClass(school_id=user.school_id, name=body.name.strip(), grade=body.grade, teacher_id=body.teacher_id)
    db.add(cls)
    db.commit()
    return class_dict(db, cls)


@router.post("/turmas/{class_id}/alunos", status_code=201)
def add_member(class_id: str, body: MemberIn, user: User = Depends(admin_only), db: Session = Depends(get_db)) -> dict:
    """O administrador adiciona o aluno à lista (sem códigos de entrada). Exige consentimento do responsável."""
    cls = _class(db, user, class_id)
    student = db.scalar(select(User).where(User.email == body.student_email.strip().lower(), User.role == Role.ALUNO))
    if student is None:
        raise NotFound("aluno não encontrado; o professor ou o próprio aluno cria a conta primeiro")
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
