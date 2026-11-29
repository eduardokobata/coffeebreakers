from datetime import datetime

from sqlalchemy import Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.base import new_id, utcnow


class Chapter(Base):
    """Capítulo: Unidade Temática (MA) ou Eixo/Prática de linguagem (LP)."""

    __tablename__ = "chapters"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    discipline: Mapped[str] = mapped_column(String(40), index=True)
    title: Mapped[str] = mapped_column(String(200))
    order: Mapped[int] = mapped_column(Integer, default=0)
    bncc_level: Mapped[str] = mapped_column(String(80))  # "Unidade Temática", "Eixo"...


class Section(Base):
    """Seção: Objeto de Conhecimento."""

    __tablename__ = "sections"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    chapter_id: Mapped[str] = mapped_column(ForeignKey("chapters.id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    order: Mapped[int] = mapped_column(Integer, default=0)
    campo: Mapped[str | None] = mapped_column(String(120), nullable=True)  # campo de atuação (LP)


class SkillNode(Base):
    """Nó: habilidade BNCC, com parâmetros iniciais do BKT definidos por educadores."""

    __tablename__ = "skill_nodes"
    id: Mapped[str] = mapped_column(String(16), primary_key=True)  # código BNCC
    section_id: Mapped[str] = mapped_column(ForeignKey("sections.id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    grade: Mapped[int] = mapped_column(Integer)
    grade_max: Mapped[int] = mapped_column(Integer)
    order: Mapped[int] = mapped_column(Integer, default=0)
    p_init: Mapped[float] = mapped_column(Float, default=0.2)
    p_learn: Mapped[float] = mapped_column(Float, default=0.15)
    p_slip: Mapped[float] = mapped_column(Float, default=0.1)
    p_guess: Mapped[float] = mapped_column(Float, default=0.2)
    mapping_status: Mapped[str] = mapped_column(String(20), default="validado")  # | a_validar


class PrerequisiteEdge(Base):
    """Vínculo do grafo-base (fixo na PoC). Proposto por LLM, validado por educador."""

    __tablename__ = "prerequisite_edges"
    __table_args__ = (UniqueConstraint("prerequisite_id", "dependent_id"),)
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    prerequisite_id: Mapped[str] = mapped_column(ForeignKey("skill_nodes.id"), index=True)
    dependent_id: Mapped[str] = mapped_column(ForeignKey("skill_nodes.id"), index=True)
    origin: Mapped[str] = mapped_column(String(30), default="llm_validado_educador")


class GraphChangeProposal(Base):
    """Proposta do mantenedor do grafo. Nunca é aplicada durante o protótipo."""

    __tablename__ = "graph_change_proposals"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    kind: Mapped[str] = mapped_column(String(20))  # adicionar_vinculo | remover_vinculo
    prerequisite_id: Mapped[str] = mapped_column(ForeignKey("skill_nodes.id"))
    dependent_id: Mapped[str] = mapped_column(ForeignKey("skill_nodes.id"))
    rationale: Mapped[str] = mapped_column(Text)
    evidence_count: Mapped[int] = mapped_column(Integer, default=0)
    proposed_by: Mapped[str] = mapped_column(String(40))  # mantenedor_grafo | llm
    status: Mapped[str] = mapped_column(String(20), default="pendente")
    review_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    applied: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
