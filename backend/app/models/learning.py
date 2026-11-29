"""Modelo do aluno: estado BKT por nó, camada pessoal do grafo e histórico."""

from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.base import new_id, utcnow


class StudentNodeState(Base):
    __tablename__ = "student_node_states"
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    node_id: Mapped[str] = mapped_column(ForeignKey("skill_nodes.id"), primary_key=True)
    mastery: Mapped[float] = mapped_column(Float)
    confidence: Mapped[str] = mapped_column(String(10), default="normal")
    observations: Mapped[int] = mapped_column(Integer, default=0)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    ever_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    unlocked: Mapped[bool] = mapped_column(Boolean, default=False)
    provisional: Mapped[bool] = mapped_column(Boolean, default=False)
    source: Mapped[str] = mapped_column(String(20), default="aulas")  # nivelamento | aulas
    updated_at: Mapped[datetime] = mapped_column(default=utcnow, onupdate=utcnow)


class StudentEdgeWeight(Base):
    """Camada pessoal: peso de cada vínculo para este aluno (aumenta quando o vínculo explica lacunas)."""

    __tablename__ = "student_edge_weights"
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    prerequisite_id: Mapped[str] = mapped_column(ForeignKey("skill_nodes.id"), primary_key=True)
    dependent_id: Mapped[str] = mapped_column(ForeignKey("skill_nodes.id"), primary_key=True)
    weight: Mapped[float] = mapped_column(Float, default=1.0)


class AnswerEvent(Base):
    __tablename__ = "answer_events"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    question_id: Mapped[str | None] = mapped_column(ForeignKey("questions.id"), nullable=True)
    homework_item_id: Mapped[str | None] = mapped_column(ForeignKey("homework_items.id"), nullable=True)
    context: Mapped[str] = mapped_column(String(20))  # estudo|nivelamento|diagnostico|revisao|minijogo|tarefa
    response: Mapped[str | None] = mapped_column(String(200), nullable=True)
    correct: Mapped[bool] = mapped_column(Boolean)
    nodes: Mapped[list] = mapped_column(JSON)  # [[node_id, peso], ...]
    mastery_before: Mapped[dict] = mapped_column(JSON, default=dict)
    mastery_after: Mapped[dict] = mapped_column(JSON, default=dict)
    answered_at: Mapped[datetime] = mapped_column(default=utcnow, index=True)


class PlacementSession(Base):
    __tablename__ = "placement_sessions"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    total: Mapped[int] = mapped_column(Integer)
    quick: Mapped[bool] = mapped_column(Boolean, default=False)
    answers: Mapped[list] = mapped_column(JSON, default=list)  # [[node_id, question_id, correct], ...]
    status: Mapped[str] = mapped_column(String(20), default="em_andamento")
    started_at: Mapped[datetime] = mapped_column(default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(nullable=True)


class DiagnosisSession(Base):
    __tablename__ = "diagnosis_sessions"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    target_node_id: Mapped[str] = mapped_column(ForeignKey("skill_nodes.id"))
    trigger: Mapped[str] = mapped_column(String(30))  # erro | dominio_baixo
    status: Mapped[str] = mapped_column(String(20), default="investigando")  # | revisao | concluido
    # Domínio e pesos pessoais no início: o diagnóstico é reconstruído por replay das sondagens.
    state: Mapped[dict] = mapped_column(JSON, default=dict)
    probes: Mapped[list] = mapped_column(JSON, default=list)  # [[nó, acertou, domínio_depois], ...]
    skipped: Mapped[list] = mapped_column(JSON, default=list)
    gaps: Mapped[list] = mapped_column(JSON, default=list)
    review: Mapped[list] = mapped_column(JSON, default=list)  # [{node_id, kind, done, attempts}]
    created_at: Mapped[datetime] = mapped_column(default=utcnow, index=True)
    finished_at: Mapped[datetime | None] = mapped_column(nullable=True)


class MasterySnapshot(Base):
    """Instantâneo diário do domínio por capítulo (base das tendências dos relatórios)."""

    __tablename__ = "mastery_snapshots"
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    chapter_id: Mapped[str] = mapped_column(ForeignKey("chapters.id"), primary_key=True)
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    mastery: Mapped[float] = mapped_column(Float)
