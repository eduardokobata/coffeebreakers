"""Regras de pareamento do WhatsApp, sem dependência da Evolution API."""

import hashlib
import re
import secrets
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import WhatsAppContact, WhatsAppPairingToken
from app.models.base import utcnow
from app.services import access

PENDING = "pendente"
LINKED = "vinculado"
BLOCKED = "bloqueado"
_PHONE = re.compile(r"^\+[1-9]\d{7,14}$")
_PHONE_CHARS = re.compile(r"^[+\d\s().-]+$")
_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class PairingError(ValueError):
    pass


def normalize_phone(value: str) -> str:
    """Aceita uma escrita humana, mas exige o código de país do formato E.164."""
    raw = value.strip()
    if not raw or not raw.startswith("+") or not _PHONE_CHARS.fullmatch(raw):
        raise PairingError("informe o telefone no formato internacional, por exemplo +55 91 99999-9999")
    normalized = "+" + "".join(re.findall(r"\d", raw))
    if not _PHONE.fullmatch(normalized):
        raise PairingError("informe o telefone no formato internacional, por exemplo +55 91 99999-9999")
    return normalized


def mask_phone(phone_e164: str) -> str:
    return f"{phone_e164[:3]}••••••{phone_e164[-4:]}"


def _hash(code: str) -> str:
    return hashlib.sha256(code.replace("-", "").strip().upper().encode()).hexdigest()


def _new_code() -> str:
    raw = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(10))
    return f"{raw[:5]}-{raw[5:]}"


def contact_view(contact: WhatsAppContact | None) -> dict:
    if contact is None:
        return {"configured": False, "status": None, "phone": None, "linked_at": None}
    return {
        "configured": True,
        "status": contact.status,
        "phone": mask_phone(contact.phone_e164),
        "linked_at": contact.linked_at.isoformat() if contact.linked_at else None,
    }


def contact_for_student(db: Session, student_id: str) -> WhatsAppContact | None:
    return db.get(WhatsAppContact, student_id)


def register_phone(db: Session, student_id: str, phone: str) -> WhatsAppContact:
    access.require_consent(db, student_id)
    normalized = normalize_phone(phone)
    existing = db.scalar(select(WhatsAppContact).where(WhatsAppContact.phone_e164 == normalized))
    if existing is not None and existing.student_id != student_id:
        raise PairingError("este número já está vinculado a outro aluno")

    contact = db.get(WhatsAppContact, student_id)
    if contact is None:
        contact = WhatsAppContact(student_id=student_id, phone_e164=normalized, status=PENDING)
        db.add(contact)
    else:
        contact.phone_e164 = normalized
        contact.status = PENDING
        contact.remote_jid = None
        contact.linked_at = None
    invalidate_open_tokens(db, student_id)
    # O código pode ser solicitado na mesma transação; garante que o contato já seja encontrável.
    db.flush()
    return contact


def invalidate_open_tokens(db: Session, student_id: str, at: datetime | None = None) -> None:
    now = at or utcnow()
    for token in db.scalars(
        select(WhatsAppPairingToken).where(
            WhatsAppPairingToken.student_id == student_id,
            WhatsAppPairingToken.used_at.is_(None),
            WhatsAppPairingToken.invalidated_at.is_(None),
        )
    ).all():
        token.invalidated_at = now


def issue_pairing_code(db: Session, student_id: str, ttl_minutes: int, at: datetime | None = None) -> tuple[str, WhatsAppPairingToken]:
    access.require_consent(db, student_id)
    contact = contact_for_student(db, student_id)
    if contact is None:
        raise PairingError("cadastre primeiro o número de WhatsApp da criança")
    if contact.status == BLOCKED:
        raise PairingError("o consentimento precisa estar ativo para gerar um código")

    now = at or utcnow()
    invalidate_open_tokens(db, student_id, now)
    code = _new_code()
    token = WhatsAppPairingToken(
        student_id=student_id,
        guardian_id=access.get_profile(db, student_id).guardian_id,
        token_hash=_hash(code),
        created_at=now,
        expires_at=now + timedelta(minutes=ttl_minutes),
    )
    db.add(token)
    return code, token


def confirm_pairing(db: Session, phone: str, code: str, remote_jid: str | None = None,
                    at: datetime | None = None) -> WhatsAppContact:
    """Confirma o código enviado pela criança; será usado pelo adaptador de webhook."""
    now = at or utcnow()
    contact = db.scalar(select(WhatsAppContact).where(WhatsAppContact.phone_e164 == normalize_phone(phone)))
    if contact is None or contact.status == BLOCKED:
        raise PairingError("não há um pareamento disponível para este número")
    access.require_consent(db, contact.student_id)
    token = db.scalar(
        select(WhatsAppPairingToken).where(
            WhatsAppPairingToken.student_id == contact.student_id,
            WhatsAppPairingToken.token_hash == _hash(code),
        )
    )
    if token is None or token.used_at is not None or token.invalidated_at is not None or token.expires_at <= now:
        raise PairingError("código de pareamento inválido ou expirado")

    token.used_at = now
    contact.status = LINKED
    contact.remote_jid = remote_jid
    contact.linked_at = now
    return contact


def disable_for_consent(db: Session, student_id: str, at: datetime | None = None) -> None:
    contact = contact_for_student(db, student_id)
    if contact is not None:
        contact.status = BLOCKED
        contact.remote_jid = None
        contact.linked_at = None
    invalidate_open_tokens(db, student_id, at)


def unlink_phone(db: Session, student_id: str, at: datetime | None = None) -> None:
    invalidate_open_tokens(db, student_id, at)
    contact = contact_for_student(db, student_id)
    if contact is not None:
        db.delete(contact)
