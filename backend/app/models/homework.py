"""Tarefas de casa criadas pelo professor (rótulo "Conteúdo do professor").

O conteúdo da plataforma não é atribuído como tarefa: o professor cria as próprias
questões (formulário ou upload com OCR) e informa o gabarito.
"""

from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.base import new_id, utcnow


class Homework(Base):
    __tablename__ = "homeworks"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    teacher_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    class_id: Mapped[str | None] = mapped_column(ForeignKey("classes.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(200))
    instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source: Mapped[str] = mapped_column(String(20), default="formulario")  # formulario | upload
    ocr_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)

    items: Mapped[list["HomeworkItem"]] = relationship(
        cascade="all, delete-orphan", order_by="HomeworkItem.position", lazy="selectin"
    )
    targets: Mapped[list["HomeworkTarget"]] = relationship(cascade="all, delete-orphan", lazy="selectin")


class HomeworkItem(Base):
    __tablename__ = "homework_items"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    homework_id: Mapped[str] = mapped_column(ForeignKey("homeworks.id"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    stem: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(String(20))  # multipla_escolha | numerica
    options: Mapped[list | None] = mapped_column(JSON, nullable=True)
    answer: Mapped[str] = mapped_column(String(200))  # gabarito informado pelo professor
    difficulty: Mapped[int] = mapped_column(Integer, default=3)
    skills: Mapped[list] = mapped_column(JSON)  # [[nó, peso 1|2], ...] escolhidos pelo professor


class HomeworkTarget(Base):
    __tablename__ = "homework_targets"
    __table_args__ = (UniqueConstraint("homework_id", "student_id"),)
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    homework_id: Mapped[str] = mapped_column(ForeignKey("homeworks.id"), index=True)
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)


class HomeworkAnswer(Base):
    __tablename__ = "homework_answers"
    __table_args__ = (UniqueConstraint("item_id", "student_id"),)
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    homework_id: Mapped[str] = mapped_column(ForeignKey("homeworks.id"), index=True)
    item_id: Mapped[str] = mapped_column(ForeignKey("homework_items.id"), index=True)
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    response: Mapped[str] = mapped_column(String(200))
    correct: Mapped[bool] = mapped_column(Boolean)
    answered_at: Mapped[datetime] = mapped_column(default=utcnow)
