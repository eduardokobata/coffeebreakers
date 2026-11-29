"""Quem pode ver/tratar os dados de qual aluno, e o portão de consentimento."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain import consent as c
from app.errors import NotFound
from app.models import ClassMembership, ConsentRecord, SchoolClass, StudentProfile, User
from app.models.accounts import Role


def consent_records(db: Session, student_id: str) -> list[c.ConsentRecord]:
    rows = db.scalars(select(ConsentRecord).where(ConsentRecord.student_id == student_id)).all()
    return [c.ConsentRecord(r.guardian_id, r.student_id, r.granted_at, r.revoked_at) for r in rows]


def get_profile(db: Session, student_id: str) -> StudentProfile:
    profile = db.get(StudentProfile, student_id)
    if profile is None:
        raise NotFound("aluno não encontrado")
    return profile


def has_consent(db: Session, student_id: str) -> bool:
    profile = get_profile(db, student_id)
    return c.has_active_consent(consent_records(db, student_id), student_id, profile.guardian_id)


def require_consent(db: Session, student_id: str) -> None:
    """Chamado antes de qualquer tratamento de dados da criança."""
    profile = get_profile(db, student_id)
    c.require_consent(consent_records(db, student_id), student_id, profile.guardian_id)


def teacher_student_ids(db: Session, teacher_id: str) -> set[str]:
    rows = db.execute(
        select(ClassMembership.student_id)
        .join(SchoolClass, SchoolClass.id == ClassMembership.class_id)
        .where(SchoolClass.teacher_id == teacher_id)
    ).all()
    return {r[0] for r in rows}


def can_view_student(db: Session, actor: User, student_id: str) -> bool:
    if actor.role == Role.ALUNO:
        return actor.id == student_id
    if actor.role == Role.RESPONSAVEL:
        profile = db.get(StudentProfile, student_id)
        return profile is not None and profile.guardian_id == actor.id
    if actor.role == Role.PROFESSOR:
        return student_id in teacher_student_ids(db, actor.id)
    return False  # admin vê listas de turma, não dados de aprendizagem


def ensure_can_view(db: Session, actor: User, student_id: str) -> None:
    if not can_view_student(db, actor, student_id):
        raise PermissionError("sem acesso aos dados deste aluno")
