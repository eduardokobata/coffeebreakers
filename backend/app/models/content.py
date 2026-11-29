from datetime import datetime

from sqlalchemy import JSON, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.base import new_id, utcnow


class Question(Base):
    """Questão do banco curado. Só questões com status "aprovado" vão para o aluno.

    Rascunhos gerados por LLM entram como "em_revisao" (ou "reprovada_verificacao" se
    falharem na verificação por código) e só viram "aprovado" pela decisão de um educador.
    """

    __tablename__ = "questions"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    stem: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(String(20))  # multipla_escolha | numerica
    options: Mapped[list | None] = mapped_column(JSON, nullable=True)
    answer: Mapped[str] = mapped_column(String(200))
    solution: Mapped[str | None] = mapped_column(Text, nullable=True)  # resolução comentada
    difficulty: Mapped[int] = mapped_column(Integer)  # 1..5
    source: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(20), default="aprovado")

    skills: Mapped[list["QuestionSkill"]] = relationship(cascade="all, delete-orphan", lazy="selectin")


class QuestionSkill(Base):
    __tablename__ = "question_skills"
    __table_args__ = (UniqueConstraint("question_id", "node_id"),)
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    question_id: Mapped[str] = mapped_column(ForeignKey("questions.id"), index=True)
    node_id: Mapped[str] = mapped_column(ForeignKey("skill_nodes.id"), index=True)
    weight: Mapped[int] = mapped_column(Integer)  # 1 ou 2
    position: Mapped[int] = mapped_column(Integer, default=0)


class QuestionReview(Base):
    """Origem e revisão de uma questão gerada por LLM (verificação automática + decisão do educador)."""

    __tablename__ = "question_reviews"
    question_id: Mapped[str] = mapped_column(ForeignKey("questions.id"), primary_key=True)
    generated_by: Mapped[str] = mapped_column(String(80))
    requested_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    problems: Mapped[list] = mapped_column(JSON, default=list)  # motivos da verificação automática
    review_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class ContentItem(Base):
    """Explicação, exemplo resolvido ou roteiro de áudio de um nó, com nível de confiança."""

    __tablename__ = "content_items"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    node_id: Mapped[str] = mapped_column(ForeignKey("skill_nodes.id"), index=True)
    kind: Mapped[str] = mapped_column(String(30))  # explicacao | exemplo_resolvido
    variant: Mapped[str | None] = mapped_column(String(20), nullable=True)  # curta | padrao | aprofundada
    body: Mapped[str] = mapped_column(Text)
    trust: Mapped[str] = mapped_column(String(30))  # TrustLevel
    generated_by: Mapped[str] = mapped_column(String(60), default="curadoria")
    usage_count: Mapped[int] = mapped_column(Integer, default=0)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)  # ex.: problemas da verificação automática
    validated_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    validated_at: Mapped[datetime | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class ContentApproval(Base):
    """Histórico de aprovação do pacote de conteúdo de um nó (rejeição exige justificativa)."""

    __tablename__ = "content_approvals"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    node_id: Mapped[str] = mapped_column(ForeignKey("skill_nodes.id"), index=True)
    status: Mapped[str] = mapped_column(String(20))  # aprovado | rejeitado
    justification: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewer_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class ContentFlag(Base):
    """Botão "isto parece errado"."""

    __tablename__ = "content_flags"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    content_item_id: Mapped[str | None] = mapped_column(ForeignKey("content_items.id"), nullable=True)
    question_id: Mapped[str | None] = mapped_column(ForeignKey("questions.id"), nullable=True)
    reported_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved: Mapped[bool] = mapped_column(default=False)
    resolution: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class CorpusPassage(Base):
    """Trecho de livro autorizado usado na verificação de ancoragem (sintético na PoC)."""

    __tablename__ = "corpus_passages"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    node_id: Mapped[str] = mapped_column(ForeignKey("skill_nodes.id"), index=True)
    source_title: Mapped[str] = mapped_column(String(200))
    text: Mapped[str] = mapped_column(Text)
    terms: Mapped[list] = mapped_column(JSON)
