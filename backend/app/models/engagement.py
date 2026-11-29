"""Minijogos (variações verificadas e partidas) e engajamento (conquistas, eventos de uso)."""

from datetime import datetime

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.base import new_id, utcnow


class MinigameVariant(Base):
    """Parâmetros de uma variação. Gerada uma vez e servida a todos; só é jogável se passou na autoverificação."""

    __tablename__ = "minigame_variants"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    template_id: Mapped[str] = mapped_column(String(40), index=True)
    mode: Mapped[str] = mapped_column(String(40))
    node_id: Mapped[str] = mapped_column(ForeignKey("skill_nodes.id"), index=True)
    level: Mapped[int] = mapped_column(Integer)
    seed: Mapped[int] = mapped_column(Integer)
    params: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(20))  # jogavel | rejeitado
    problems: Mapped[str | None] = mapped_column(Text, nullable=True)
    trust: Mapped[str] = mapped_column(String(30))
    generated_by: Mapped[str] = mapped_column(String(40))
    play_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class MinigameSession(Base):
    __tablename__ = "minigame_sessions"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    variant_id: Mapped[str] = mapped_column(ForeignKey("minigame_variants.id"))
    public: Mapped[dict] = mapped_column(JSON)
    guesses: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(20), default="jogando")  # jogando | desafio | concluido
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    result: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    challenge_question_id: Mapped[str | None] = mapped_column(ForeignKey("questions.id"), nullable=True)
    challenge_correct: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    started_at: Mapped[datetime] = mapped_column(default=utcnow, index=True)
    finished_at: Mapped[datetime | None] = mapped_column(nullable=True)


class StudentBadge(Base):
    __tablename__ = "student_badges"
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    badge_id: Mapped[str] = mapped_column(String(40), primary_key=True)
    earned_at: Mapped[datetime] = mapped_column(default=utcnow)


class EngagementEvent(Base):
    """Uso dos recursos de gamificação (métrica de popularidade do piloto, seção 11)."""

    __tablename__ = "engagement_events"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    feature: Mapped[str] = mapped_column(String(30), index=True)  # questao | minijogo | revisao | desbloqueio | sequencia | avatar
    action: Mapped[str] = mapped_column(String(40))
    meta: Mapped[dict] = mapped_column(JSON, default=dict)
    at: Mapped[datetime] = mapped_column(default=utcnow, index=True)
