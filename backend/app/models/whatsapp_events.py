from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.base import new_id, utcnow


class WhatsAppInboundMessage(Base):
    __tablename__ = "whatsapp_inbound_messages"

    provider_message_id: Mapped[str] = mapped_column(String(180), primary_key=True)
    student_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    sender_jid: Mapped[str] = mapped_column(String(120), index=True)
    command: Mapped[str | None] = mapped_column(String(32), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="recebido")
    received_at: Mapped[datetime] = mapped_column(default=utcnow)


class WhatsAppOutboundMessage(Base):
    __tablename__ = "whatsapp_outbound_messages"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    student_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    recipient_jid: Mapped[str] = mapped_column(String(120), index=True)
    template: Mapped[str] = mapped_column(String(48))
    provider_message_id: Mapped[str | None] = mapped_column(String(180), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="pendente")
    error: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
