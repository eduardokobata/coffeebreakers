"""Relatórios diários (uma versão por aluno, público e dia) e trilha de auditoria de exportações."""

from datetime import date, datetime

from sqlalchemy import JSON, Date, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.base import new_id, utcnow


class Report(Base):
    __tablename__ = "reports"
    __table_args__ = (UniqueConstraint("student_id", "audience", "day"),)
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    audience: Mapped[str] = mapped_column(String(20))  # aluno | responsavel | professor
    day: Mapped[date] = mapped_column(Date, index=True)
    facts: Mapped[dict] = mapped_column(JSON)
    text: Mapped[str] = mapped_column(Text)
    generator: Mapped[str] = mapped_column(String(40))  # llm:<provedor> | template | template:fallback
    problems: Mapped[list] = mapped_column(JSON, default=list)  # motivos do fallback (validador factual)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class AuditLog(Base):
    """Exportações em PDF levam dados da criança para fora do app: ficam registradas."""

    __tablename__ = "audit_logs"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    actor_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    action: Mapped[str] = mapped_column(String(40))
    subject_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    meta: Mapped[dict] = mapped_column(JSON, default=dict)
    at: Mapped[datetime] = mapped_column(default=utcnow)
