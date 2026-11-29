"""Webhook Evolution: valida, deduplica e responde sem registrar texto bruto."""

import hmac
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.models import WhatsAppContact, WhatsAppConversation, WhatsAppInboundMessage, WhatsAppOutboundMessage
from app.services import access
from app.services import whatsapp_pairing
from app.services import whatsapp_games
from app.services import whatsapp_study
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
    phone = _phone_from_jid(jid)
    pairing_contact = None
    if command == "VINCULAR" and phone and argument.strip():
        pairing_contact = db.scalar(select(WhatsAppContact).where(WhatsAppContact.phone_e164 == phone))
        # Contatos particulares não entram na auditoria nem recebem resposta.
        if pairing_contact is None:
            return None, None, "ignorado"
    elif command == "VINCULAR":
        return None, None, "ignorado"
    else:
        pairing_contact = db.scalar(select(WhatsAppContact).where(
            WhatsAppContact.remote_jid == jid,
            WhatsAppContact.status == whatsapp_pairing.LINKED,
        ))
        # A consulta a cada evento cobre revogação de consentimento e desvinculação.
        if pairing_contact is None or not access.has_consent(db, pairing_contact.student_id):
            return None, None, "ignorado"

    incoming = WhatsAppInboundMessage(provider_message_id=message_id, sender_jid=jid, command=command or None)
    db.add(incoming)
    if command == "VINCULAR":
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
    contact = pairing_contact
    conversation = db.get(WhatsAppConversation, contact.student_id) if contact else None
    if contact and conversation and conversation.phase == "minijogo" and command not in {"PARAR", "AJUDA", "HELP", "STATUS"}:
        incoming.student_id, incoming.status = contact.student_id, "processado"
        db.commit()
        reply, template = whatsapp_games.answer(db, contact.student_id, text), "minijogo"
    elif contact and command == "JOGOS":
        incoming.student_id, incoming.status = contact.student_id, "processado"
        db.commit()
        reply, template = whatsapp_games.menu(db, contact.student_id), "menu_minijogos"
    elif contact and command == "JOGAR":
        incoming.student_id, incoming.status = contact.student_id, "processado"
        db.commit()
        reply, template = whatsapp_games.start(db, contact.student_id, argument), "minijogo"
    elif contact and command in {"AJUDA", "HELP"}:
        incoming.student_id, incoming.status = contact.student_id, "processado"
        db.commit()
        reply, template = whatsapp_study.help_message(), "ajuda"
    elif contact and command == "STATUS":
        incoming.student_id, incoming.status = contact.student_id, "processado"
        db.commit()
        reply, template = whatsapp_study.status(db, contact.student_id), "status"
    elif contact and command == "PARAR":
        incoming.student_id, incoming.status = contact.student_id, "processado"
        db.commit()
        reply, template = whatsapp_study.pause(db, contact.student_id), "pausado"
    elif contact and command == "COMEÇAR":
        incoming.student_id, incoming.status = contact.student_id, "processado"
        db.commit()
        reply, template = whatsapp_study.next_message(db, contact.student_id), "atividade"
    elif contact and command in {"A", "B", "C", "D", "1", "2", "3", "4"}:
        incoming.student_id, incoming.status = contact.student_id, "processado"
        db.commit()
        reply, template = whatsapp_study.answer_message(db, contact.student_id, command), "feedback"
    elif contact:
        incoming.student_id, incoming.status = contact.student_id, "processado"
        db.commit()
        reply, template = "Não entendi. " + whatsapp_study.help_message(), "orientacao"
    else:
        incoming.status = "ignorado"
        db.commit()
        return None, None, "ignorado"
    outgoing = WhatsAppOutboundMessage(student_id=contact.student_id, recipient_jid=jid, template=template)
    db.add(outgoing)
    db.commit()
    return outgoing.id, reply, "processado"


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
            # Exceções do provedor podem ecoar o conteúdo da mensagem; não o persista.
            outgoing.error = f"falha de envio ({type(exc).__name__})"
        db.commit()
    return {"status": status}
