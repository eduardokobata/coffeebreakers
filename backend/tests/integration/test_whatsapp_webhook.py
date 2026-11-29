from app.config import get_settings
from app.models import Question, WhatsAppConversation, WhatsAppInboundMessage, WhatsAppOutboundMessage
from app.services import whatsapp_pairing
from app.services import whatsapp_study
from app.whatsapp.evolution import set_client
from app.api.whatsapp import _answer, evolution_webhook


class FakeEvolution:
    def __init__(self):
        self.sent = []

    def send_text(self, recipient, text):
        self.sent.append((recipient, text))
        return "out-1"


def test_webhook_confirms_pairing_sends_reply_and_deduplicates(db_session):
    whatsapp_pairing.register_phone(db_session, "aluno-lucas", "+55 91 98888-7777")
    code, _ = whatsapp_pairing.issue_pairing_code(db_session, "aluno-lucas", ttl_minutes=15)
    db_session.commit()
    settings, fake = get_settings(), FakeEvolution()
    saved = settings.whatsapp_webhook_secret, settings.evolution_instance
    settings.whatsapp_webhook_secret, settings.evolution_instance = "segredo", "estudo"
    set_client(fake)
    payload = {"instance": "estudo", "data": {"key": {"id": "in-1", "remoteJid": "5591988887777@s.whatsapp.net", "fromMe": False}, "message": {"conversation": f"VINCULAR {code}"}}}
    try:
        assert evolution_webhook("segredo", payload, db_session) == {"status": "processado"}
        assert len(fake.sent) == 1
        assert db_session.get(WhatsAppInboundMessage, "in-1").student_id == "aluno-lucas"
        outgoing = db_session.query(WhatsAppOutboundMessage).one()
        assert outgoing.status == "enviado"
        assert evolution_webhook("segredo", payload, db_session) == {"status": "duplicado"}
        assert len(fake.sent) == 1
        start = {"instance": "estudo", "data": {"key": {"id": "in-2", "remoteJid": "5591988887777@s.whatsapp.net", "fromMe": False}, "message": {"conversation": "COMEÇAR"}}}
        assert evolution_webhook("segredo", start, db_session) == {"status": "processado"}
        assert "Responda A, B, C ou D" in fake.sent[-1][1]
        assert db_session.get(WhatsAppConversation, "aluno-lucas").question_id is not None
    finally:
        settings.whatsapp_webhook_secret, settings.evolution_instance = saved
        set_client(None)


def test_webhook_ignores_unregistered_personal_contact_without_storing_jid(db_session):
    result = _answer(db_session, "private-1", "5511990000000@s.whatsapp.net", "COMEÇAR")
    assert result == (None, None, "ignorado")
    assert db_session.get(WhatsAppInboundMessage, "private-1") is None


def test_webhook_ignores_contact_after_consent_revocation(db_session):
    whatsapp_pairing.register_phone(db_session, "aluno-lucas", "+55 91 98888-7777")
    code, _ = whatsapp_pairing.issue_pairing_code(db_session, "aluno-lucas", ttl_minutes=15)
    db_session.commit()
    whatsapp_pairing.confirm_pairing(db_session, "+55 91 98888-7777", code, remote_jid="5591988887777@s.whatsapp.net")
    whatsapp_pairing.disable_for_consent(db_session, "aluno-lucas")
    db_session.commit()

    result = _answer(db_session, "revoked-1", "5591988887777@s.whatsapp.net", "COMEÇAR")
    assert result == (None, None, "ignorado")
    assert db_session.get(WhatsAppInboundMessage, "revoked-1") is None


def test_start_resumes_the_same_question_after_pause(db_session):
    question = db_session.get(Question, "EF06MA01-q3")
    conversation = WhatsAppConversation(
        student_id="aluno-lucas", question_id=question.id, context="estudo", phase="pausado",
    )
    db_session.add(conversation)
    db_session.commit()

    reply = whatsapp_study.next_message(db_session, "aluno-lucas")

    assert question.stem in reply
    assert db_session.get(WhatsAppConversation, "aluno-lucas").phase == "estudo"
