"""Vínculo entre aluno e canal WhatsApp.

O telefone só é registrado pelo responsável e o código de pareamento nunca é
guardado em texto puro. O webhook da Evolution confirma o código e vincula o
JID somente quando o consentimento está ativo.
"""

from datetime import datetime

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.base import new_id, utcnow


class WhatsAppContact(Base):
    __tablename__ = "whatsapp_contacts"
    __table_args__ = (UniqueConstraint("phone_e164", name="uq_whatsapp_contacts_phone"),)

    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    phone_e164: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    # pendente: aguardando VINCULAR; vinculado: código confirmado; bloqueado: consentimento revogado.
    status: Mapped[str] = mapped_column(String(20), default="pendente", index=True)
    remote_jid: Mapped[str | None] = mapped_column(String(120), nullable=True, unique=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(default=utcnow, onupdate=utcnow)
    linked_at: Mapped[datetime | None] = mapped_column(nullable=True)


class WhatsAppPairingToken(Base):
    __tablename__ = "whatsapp_pairing_tokens"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    guardian_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(index=True)
    used_at: Mapped[datetime | None] = mapped_column(nullable=True)
    invalidated_at: Mapped[datetime | None] = mapped_column(nullable=True)
