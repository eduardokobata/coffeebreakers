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


# --- Regressão: loop reenviando a mesma questão após corrigir a resposta ---------------

JID = "5591988887777@s.whatsapp.net"


def _link(db_session, student_id="aluno-lucas"):
    whatsapp_pairing.register_phone(db_session, student_id, "+55 91 98888-7777")
    code, _ = whatsapp_pairing.issue_pairing_code(db_session, student_id, ttl_minutes=15)
    db_session.commit()
    whatsapp_pairing.confirm_pairing(db_session, "+55 91 98888-7777", code, remote_jid=JID)
    db_session.commit()


def _letter_for(question, correct: bool) -> str:
    index = question.options.index(question.answer)
    if not correct:
        index = next(i for i in range(min(4, len(question.options))) if i != index)
    return "ABCD"[index]


def _pending(db_session, student_id="aluno-lucas"):
    db_session.expire_all()
    row = db_session.get(WhatsAppConversation, student_id)
    return row.question_id, row.context


def _answer_pending(db_session, msg_id, correct, student_id="aluno-lucas"):
    question_id, _ = _pending(db_session, student_id)
    letter = _letter_for(db_session.get(Question, question_id), correct)
    return question_id, _answer(db_session, msg_id, JID, letter)


def _answered(db_session, question_id, student_id="aluno-lucas"):
    from app.models import AnswerEvent
    return db_session.query(AnswerEvent).filter_by(student_id=student_id, question_id=question_id).count()


def test_right_and_wrong_answers_advance_instead_of_repeating_the_question(db_session):
    from app.models import StudentProfile
    _link(db_session)
    db_session.get(StudentProfile, "aluno-lucas").placement_status = "concluido"  # vai direto ao estudo regular
    db_session.commit()
    _answer(db_session, "start", JID, "COMEÇAR")
    assert _pending(db_session)[1] == "estudo"
    seen = []
    for i, correct in enumerate([True, False, True, False]):
        question_id, (_, reply, status) = _answer_pending(db_session, f"ans-{i}", correct)
        assert status == "processado"
        assert reply.startswith("✅ Acertou!" if correct else "❌ A resposta correta era")
        assert _answered(db_session, question_id) == 1
        next_id, _ = _pending(db_session)
        assert next_id != question_id, "a mesma questão foi reenviada após a correção"
        seen.append(question_id)
    assert len(set(seen)) > 1


def test_placement_answers_advance_and_finish_without_looping(db_session):
    _link(db_session, "aluno-bia")
    _, reply, _ = _answer(db_session, "start", JID, "COMEÇAR")
    assert _pending(db_session, "aluno-bia")[1] == "nivelamento"
    previous = None
    for i in range(40):
        question_id, context = _pending(db_session, "aluno-bia")
        if context != "nivelamento":
            break
        assert question_id != previous
        previous = question_id
        _, (_, reply, status) = _answer_pending(db_session, f"pl-{i}", i % 2 == 0, "aluno-bia")
        assert status == "processado"
    else:
        raise AssertionError("nivelamento não terminou")
    assert "Nivelamento concluído!" in reply
    assert _pending(db_session, "aluno-bia")[0] != previous


def test_duplicate_delivery_of_an_answer_is_processed_once(db_session):
    _link(db_session)
    _answer(db_session, "start", JID, "COMEÇAR")
    question_id, first = _answer_pending(db_session, "dup-1", True)
    after_first = _pending(db_session)
    letter = _letter_for(db_session.get(Question, question_id), True)
    assert _answer(db_session, "dup-1", JID, letter) == (None, None, "duplicado")
    assert _pending(db_session) == after_first
    assert _answered(db_session, question_id) == 1
    assert db_session.query(WhatsAppOutboundMessage).filter_by(template="feedback").count() == 1


def test_concurrent_delivery_that_loses_the_insert_race_is_a_duplicate(db_session, monkeypatch):
    from app.api import whatsapp as webhook
    _link(db_session)
    # Simula a outra entrega gravando a mesma mensagem entre a checagem e o INSERT.
    real_is_echo = webhook._is_echo

    def racing(db, message_id):
        db_session.add(WhatsAppInboundMessage(provider_message_id=message_id, sender_jid=JID, status="processado"))
        db_session.commit()
        return real_is_echo(db, message_id)

    monkeypatch.setattr(webhook, "_is_echo", racing)
    assert _answer(db_session, "race-1", JID, "COMEÇAR") == (None, None, "duplicado")
    assert db_session.query(WhatsAppOutboundMessage).count() == 0


def test_echo_of_our_own_reply_is_ignored(db_session):
    _link(db_session)
    db_session.add(WhatsAppOutboundMessage(student_id="aluno-lucas", recipient_jid=JID, template="atividade",
                                           provider_message_id="echo-1", status="enviado"))
    db_session.commit()
    assert _answer(db_session, "echo-1", JID, "COMEÇAR") == (None, None, "duplicado")
    assert db_session.get(WhatsAppInboundMessage, "echo-1") is None


def test_processing_failure_replies_once_and_is_not_reprocessed(db_session, monkeypatch):
    _link(db_session)

    def boom(*_args, **_kwargs):
        raise RuntimeError("falha interna com dados sensíveis")

    monkeypatch.setattr(whatsapp_study, "next_message", boom)
    _, reply, status = _answer(db_session, "fail-1", JID, "COMEÇAR")
    assert status == "erro"
    assert "sensíveis" not in reply
    assert db_session.get(WhatsAppInboundMessage, "fail-1").status == "erro"
    assert _answer(db_session, "fail-1", JID, "COMEÇAR") == (None, None, "duplicado")


def test_stale_pending_question_is_discarded_and_the_flow_moves_on(db_session):
    _link(db_session)
    question = db_session.get(Question, "EF06MA01-q3")
    # Contexto de revisão sem revisão aberta: o seletor recusa a questão.
    db_session.add(WhatsAppConversation(student_id="aluno-lucas", question_id=question.id,
                                        context="revisao", phase="revisao"))
    db_session.commit()
    _, reply, status = _answer(db_session, "stale-1", JID, _letter_for(question, True))
    assert status == "processado"
    assert "não está mais disponível" in reply
    assert _pending(db_session)[0] != question.id


def test_long_unknown_word_does_not_overflow_the_audit_column(db_session):
    _link(db_session)
    _, reply, status = _answer(db_session, "long-1", JID, "X" * 80)
    assert status == "processado"
    assert reply.startswith("Não entendi")
    assert len(db_session.get(WhatsAppInboundMessage, "long-1").command) <= 32


def test_batched_or_odd_payloads_are_ignored_instead_of_crashing(db_session):
    settings = get_settings()
    saved = settings.whatsapp_webhook_secret, settings.evolution_instance
    settings.whatsapp_webhook_secret, settings.evolution_instance = "segredo", "estudo"
    fake = FakeEvolution()
    set_client(fake)
    try:
        batch = {"instance": "estudo", "event": "messages.upsert", "data": [
            {"key": {"id": "h1", "remoteJid": JID, "fromMe": False}, "message": {"conversation": "COMEÇAR"}},
        ]}
        assert evolution_webhook("segredo", batch, db_session) == {"status": "ignorado"}
        assert evolution_webhook("segredo", [batch], db_session) == {"status": "ignorado"}
        odd = {"instance": "estudo", "data": {"key": ["x"], "message": "texto"}}
        assert evolution_webhook("segredo", odd, db_session) == {"status": "ignorado"}
        assert fake.sent == []
    finally:
        settings.whatsapp_webhook_secret, settings.evolution_instance = saved
        set_client(None)
