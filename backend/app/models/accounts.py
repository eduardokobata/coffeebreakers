from datetime import date, datetime
from enum import Enum

from sqlalchemy import Date, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.base import new_id, utcnow


class Role(str, Enum):
    ALUNO = "aluno"
    RESPONSAVEL = "responsavel"
    PROFESSOR = "professor"
    ADMIN_ESCOLA = "admin_escola"  # "Equipe" na interface: gestão da escola (turmas, alunos, professores)
    # O antigo papel "revisor" foi incorporado ao professor (migração 20261129_03).


ROLE_LABELS = {
    Role.ALUNO.value: "Aluno",
    Role.PROFESSOR.value: "Professor",
    Role.RESPONSAVEL.value: "Responsável",
    Role.ADMIN_ESCOLA.value: "Equipe",
}


class School(Base):
    __tablename__ = "schools"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(200))


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(20), index=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    school_id: Mapped[str | None] = mapped_column(ForeignKey("schools.id"), nullable=True)
    # Informada no cadastro e nunca editada. Nula só em contas anteriores à regra.
    birth_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)

    student_profile: Mapped["StudentProfile | None"] = relationship(
        back_populates="user", foreign_keys="StudentProfile.user_id", uselist=False
    )


class StudentProfile(Base):
    """Conta da criança, sempre pendurada em um responsável (hierarquia de contas)."""

    __tablename__ = "student_profiles"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    guardian_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)  # obrigatório
    grade: Mapped[int] = mapped_column(Integer)  # ano escolar (6..9)
    placement_status: Mapped[str] = mapped_column(String(20), default="pendente")
    xp: Mapped[int] = mapped_column(Integer, default=0)
    # Foto de perfil: o Marcobô com uma skin, "<skin>-<p|f>" (app/domain/gamification.py, SKINS).
    avatar: Mapped[str] = mapped_column(String(16), default="classico-p")

    user: Mapped[User] = relationship(back_populates="student_profile", foreign_keys=[user_id])
    guardian: Mapped[User] = relationship(foreign_keys=[guardian_id])


class ConsentRecord(Base):
    __tablename__ = "consent_records"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    guardian_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    scope: Mapped[str] = mapped_column(String(50), default="tratamento_dados_estudo")
    terms_version: Mapped[str] = mapped_column(String(20), default="poc-1")
    granted_at: Mapped[datetime] = mapped_column(default=utcnow)
    revoked_at: Mapped[datetime | None] = mapped_column(nullable=True)


class SessionToken(Base):
    __tablename__ = "session_tokens"
    token: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
