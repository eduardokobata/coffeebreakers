"""Webhook Evolution: valida, deduplica e responde sem registrar texto bruto.

Garantias de entrega (cada mensagem recebida gera no máximo uma resposta):
- o ``provider_message_id`` é a chave primária da auditoria; reentregas e corridas entre
  entregas simultâneas viram ``duplicado`` em vez de reprocessar;
- ecos das nossas próprias mensagens (``fromMe`` ou ID igual a um envio nosso) são ignorados;
- uma falha ao montar a resposta marca a mensagem como ``erro`` e devolve 200, para o
  provedor não reentregar o mesmo evento em loop.
"""

import hashlib
import hmac
import logging
from collections.abc import Callable

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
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
log = logging.getLogger("app.whatsapp")

ANSWER_COMMANDS = {"A", "B", "C", "D", "1", "2", "3", "4"}
# Comandos que funcionam mesmo no meio de um minijogo.
GLOBAL_COMMANDS = {"PARAR", "AJUDA", "HELP", "STATUS"}
FALLBACK_REPLY = "Tive um problema para processar sua mensagem. Envie COMEÇAR para continuar."


def _ref(value: str) -> str:
    """Identificador curto e não reversível para logs (nunca logamos JID, telefone ou texto)."""
    return hashlib.sha256(value.encode()).hexdigest()[:10]


def _extract(payload: dict) -> tuple[str, str, str] | None:
    data = payload.get("data", payload)
    # Lotes (data em lista) são sincronização de histórico ou eventos de contatos/chats:
    # não são mensagens novas do aluno e não devem receber resposta.
    if not isinstance(data, dict):
        return None
    key, message = data.get("key") or {}, data.get("message") or {}
    if not isinstance(key, dict) or not isinstance(message, dict):
        return None
    if key.get("fromMe") or not key.get("id") or not key.get("remoteJid"):
        return None
    jid = key["remoteJid"]
    if "@g.us" in jid or jid == "status@broadcast":
        return None
    text = message.get("conversation") or (message.get("extendedTextMessage") or {}).get("text")
    return key["id"], jid, (text or "").strip()


def _phone_from_jid(jid: str) -> str | None:
    number = jid.split("@", 1)[0]
    return f"+{number}" if number.isdigit() else None


def _is_echo(db: Session, message_id: str) -> bool:
    return db.scalar(select(WhatsAppOutboundMessage.id).where(
        WhatsAppOutboundMessage.provider_message_id == message_id).limit(1)) is not None


def _route(db: Session, student_id: str, command: str, argument: str, text: str) -> tuple[Callable[[], str], str]:
    """Escolhe o handler e o template de saída a partir do comando e da fase da conversa."""
    conversation = db.get(WhatsAppConversation, student_id)
    if conversation and conversation.phase == "minijogo" and command not in GLOBAL_COMMANDS:
        return (lambda: whatsapp_games.answer(db, student_id, text)), "minijogo"
    if command == "JOGOS":
        return (lambda: whatsapp_games.menu(db, student_id)), "menu_minijogos"
    if command == "JOGAR":
        return (lambda: whatsapp_games.start(db, student_id, argument)), "minijogo"
    if command in {"AJUDA", "HELP"}:
        return whatsapp_study.help_message, "ajuda"
    if command == "STATUS":
        return (lambda: whatsapp_study.status(db, student_id)), "status"
    if command == "PARAR":
        return (lambda: whatsapp_study.pause(db, student_id)), "pausado"
    if command in {"COMEÇAR", "COMECAR"}:
        return (lambda: whatsapp_study.next_message(db, student_id)), "atividade"
    if command in ANSWER_COMMANDS:
        return (lambda: whatsapp_study.answer_message(db, student_id, command)), "feedback"
    return (lambda: "Não entendi. " + whatsapp_study.help_message()), "orientacao"


def _register_inbound(db: Session, message_id: str, jid: str, command: str) -> WhatsAppInboundMessage | None:
    """Grava a mensagem antes de processar; devolve None se outra entrega já a gravou."""
    incoming = WhatsAppInboundMessage(provider_message_id=message_id, sender_jid=jid,
                                      command=command[:32] or None, status="processando")
    db.add(incoming)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return None
    return incoming


def _answer(db: Session, message_id: str, jid: str, text: str) -> tuple[str | None, str | None, str]:
    if db.get(WhatsAppInboundMessage, message_id) or _is_echo(db, message_id):
        return None, None, "duplicado"
    command, _, argument = text.upper().partition(" ")
    argument = argument.strip()
    phone = _phone_from_jid(jid)
    if command == "VINCULAR":
        contact = db.scalar(select(WhatsAppContact).where(WhatsAppContact.phone_e164 == phone)) if phone else None
        # Contatos particulares não entram na auditoria nem recebem resposta.
        if contact is None or not argument:
            return None, None, "ignorado"
    else:
        contact = db.scalar(select(WhatsAppContact).where(
            WhatsAppContact.remote_jid == jid,
            WhatsAppContact.status == whatsapp_pairing.LINKED,
        ))
        # A consulta a cada evento cobre revogação de consentimento e desvinculação.
        if contact is None or not access.has_consent(db, contact.student_id):
            return None, None, "ignorado"

    incoming = _register_inbound(db, message_id, jid, command)
    if incoming is None:
        log.info("whatsapp: entrega concorrente descartada (msg=%s)", _ref(message_id))
        return None, None, "duplicado"

    if command == "VINCULAR":
        try:
            contact = whatsapp_pairing.confirm_pairing(db, phone, argument, remote_jid=jid)
        except (ValueError, PermissionError):
            db.rollback()
            incoming.status = "recusado"
            db.commit()
            log.info("whatsapp: vínculo recusado (msg=%s)", _ref(message_id))
            return None, None, "recusado"
        handler, template = (lambda: "✅ WhatsApp vinculado! Envie COMEÇAR quando quiser estudar."), "pareamento_confirmado"
    else:
        handler, template = _route(db, contact.student_id, command, argument, text)

    student_id = contact.student_id
    status = "processado"
    try:
        reply = handler()
    except Exception as exc:  # noqa: BLE001 - nenhuma exceção pode virar reentrega do provedor
        db.rollback()
        log.warning("whatsapp: falha ao processar (msg=%s, template=%s, erro=%s)",
                    _ref(message_id), template, type(exc).__name__)
        reply, template, status = FALLBACK_REPLY, "erro", "erro"
    incoming = db.get(WhatsAppInboundMessage, message_id)
    incoming.student_id, incoming.status = student_id, status
    outgoing = WhatsAppOutboundMessage(student_id=student_id, recipient_jid=jid, template=template)
    db.add(outgoing)
    db.commit()
    log.info("whatsapp: mensagem %s (msg=%s, comando=%s, template=%s)",
             status, _ref(message_id), command[:12] or "-", template)
    return outgoing.id, reply, status


@router.post("/api/whatsapp/webhook/{secret}")
def evolution_webhook(secret: str, payload: dict | list, db: Session = Depends(get_db)) -> dict:
    settings = get_settings()
    if not settings.whatsapp_webhook_secret or not hmac.compare_digest(secret, settings.whatsapp_webhook_secret):
        raise HTTPException(404, detail="não encontrado")
    if not isinstance(payload, dict):
        return {"status": "ignorado"}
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
            log.warning("whatsapp: envio falhou (saida=%s, erro=%s)", outgoing_id, type(exc).__name__)
        db.commit()
    return {"status": status}
