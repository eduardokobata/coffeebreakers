"""Webhook Evolution: valida, deduplica e responde sem registrar texto bruto."""

import hmac
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.models import WhatsAppInboundMessage, WhatsAppOutboundMessage
from app.services import whatsapp_pairing
from app.whatsapp.evolution import get_client

router = APIRouter(tags=["WhatsApp"])


def _extract(payload: dict) -> tuple[str, str, str] | None:
    data = payload.get("data", payload)
    key, message = data.get("key", {}), data.get("message", {})
    if key.get("fromMe") or not key.get("id") or not key.get("remoteJid"):
        return None
    jid = key["remoteJid"]
    if "@g.us" in jid:
        return None
    text = message.get("conversation") or message.get("extendedTextMessage", {}).get("text")
    return key["id"], jid, (text or "").strip()


def _phone_from_jid(jid: str) -> str | None:
    number = jid.split("@", 1)[0]
    return f"+{number}" if number.isdigit() else None


def _answer(db: Session, message_id: str, jid: str, text: str) -> tuple[str | None, str | None, str]:
    if db.get(WhatsAppInboundMessage, message_id):
        return None, None, "duplicado"
    command, _, argument = text.upper().partition(" ")
    incoming = WhatsAppInboundMessage(provider_message_id=message_id, sender_jid=jid, command=command or None)
    db.add(incoming)
    phone = _phone_from_jid(jid)
    if command == "VINCULAR" and phone and argument.strip():
        try:
            contact = whatsapp_pairing.confirm_pairing(db, phone, argument.strip(), remote_jid=jid)
        except (ValueError, PermissionError):
            incoming.status = "recusado"
            db.commit()
            return None, None, "recusado"
        incoming.student_id, incoming.status = contact.student_id, "processado"
        outgoing = WhatsAppOutboundMessage(student_id=contact.student_id, recipient_jid=jid, template="pareamento_confirmado")
        db.add(outgoing)
        db.commit()
        return outgoing.id, "✅ WhatsApp vinculado! Envie COMEÇAR quando quiser estudar.", "processado"
    incoming.status = "ignorado"
    db.commit()
    return None, None, "ignorado"


@router.post("/api/whatsapp/webhook/{secret}")
def evolution_webhook(secret: str, payload: dict, db: Session = Depends(get_db)) -> dict:
    settings = get_settings()
    if not settings.whatsapp_webhook_secret or not hmac.compare_digest(secret, settings.whatsapp_webhook_secret):
        raise HTTPException(404, detail="não encontrado")
    if settings.evolution_instance and payload.get("instance") and payload["instance"] != settings.evolution_instance:
        raise HTTPException(403, detail="instância não permitida")
    extracted = _extract(payload)
    if extracted is None:
        return {"status": "ignorado"}
    message_id, jid, text = extracted
    outgoing_id, reply, status = _answer(db, message_id, jid, text)
    if outgoing_id and reply:
        outgoing = db.get(WhatsAppOutboundMessage, outgoing_id)
        try:
            outgoing.provider_message_id = get_client().send_text(jid, reply)
            outgoing.status = "enviado"
        except Exception as exc:
            outgoing.status = "falhou"
            outgoing.error = str(exc)[:255]
        db.commit()
    return {"status": status}
