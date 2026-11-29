from datetime import timedelta

import pytest

from app.models import WhatsAppPairingToken
from app.models.base import utcnow
from app.services import whatsapp_pairing as pairing


def test_pairing_code_is_single_use_and_binds_only_registered_phone(api, db_session):
    student_id = "aluno-lucas"
    contact = pairing.register_phone(db_session, student_id, "+55 91 98888-7777")
    code, token = pairing.issue_pairing_code(db_session, student_id, ttl_minutes=15)
    db_session.commit()

    stored = db_session.get(WhatsAppPairingToken, token.id)
    assert stored.token_hash != code
    assert stored.guardian_id == "resp-maria"
    assert contact.status == pairing.PENDING

    linked = pairing.confirm_pairing(db_session, "+55 (91) 98888-7777", code, remote_jid="5591988887777@s.whatsapp.net")
    db_session.commit()
    assert linked.status == pairing.LINKED
    assert linked.remote_jid == "5591988887777@s.whatsapp.net"
    with pytest.raises(pairing.PairingError, match="inválido"):
        pairing.confirm_pairing(db_session, "+55 91 98888-7777", code)


def test_new_code_invalidates_previous_and_expired_code_is_rejected(api, db_session):
    student_id = "aluno-lucas"
    pairing.register_phone(db_session, student_id, "+55 91 98888-7777")
    first, _ = pairing.issue_pairing_code(db_session, student_id, ttl_minutes=15)
    second, _ = pairing.issue_pairing_code(db_session, student_id, ttl_minutes=15)
    assert first != second
    with pytest.raises(pairing.PairingError, match="inválido"):
        pairing.confirm_pairing(db_session, "+55 91 98888-7777", first)

    expired_code, expired = pairing.issue_pairing_code(db_session, student_id, ttl_minutes=1)
    expired.expires_at = utcnow() - timedelta(seconds=1)
    with pytest.raises(pairing.PairingError, match="expirado"):
        pairing.confirm_pairing(db_session, "+55 91 98888-7777", expired_code)


def test_consent_revocation_blocks_contact_and_invalidates_codes(api, db_session):
    student_id = "aluno-lucas"
    pairing.register_phone(db_session, student_id, "+55 91 98888-7777")
    code, _ = pairing.issue_pairing_code(db_session, student_id, ttl_minutes=15)
    pairing.disable_for_consent(db_session, student_id)
    with pytest.raises(pairing.PairingError, match="não há"):
        pairing.confirm_pairing(db_session, "+55 91 98888-7777", code)
