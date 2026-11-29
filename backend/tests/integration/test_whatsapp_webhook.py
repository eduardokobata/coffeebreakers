from app.config import get_settings
from app.models import WhatsAppInboundMessage, WhatsAppOutboundMessage
from app.whatsapp.evolution import set_client


class FakeEvolution:
    def __init__(self):
        self.sent = []

    def send_text(self, recipient, text):
        self.sent.append((recipient, text))
        return "out-1"


def test_webhook_confirms_pairing_sends_reply_and_deduplicates(api, db_session):
    guardian = api.login("maria@familia.demo")
    api.client.put("/api/responsavel/filhos/aluno-lucas/whatsapp", json={"phone": "+55 91 98888-7777"}, headers=guardian)
    code = api.client.post("/api/responsavel/filhos/aluno-lucas/whatsapp/pareamento", headers=guardian).json()["code"]
    settings, fake = get_settings(), FakeEvolution()
    saved = settings.whatsapp_webhook_secret, settings.evolution_instance
    settings.whatsapp_webhook_secret, settings.evolution_instance = "segredo", "estudo"
    set_client(fake)
    payload = {"instance": "estudo", "data": {"key": {"id": "in-1", "remoteJid": "5591988887777@s.whatsapp.net", "fromMe": False}, "message": {"conversation": f"VINCULAR {code}"}}}
    try:
        response = api.client.post("/api/whatsapp/webhook/segredo", json=payload)
        assert response.json() == {"status": "processado"}
        assert len(fake.sent) == 1
        assert db_session.get(WhatsAppInboundMessage, "in-1").student_id == "aluno-lucas"
        outgoing = db_session.query(WhatsAppOutboundMessage).one()
        assert outgoing.status == "enviado"
        assert api.client.post("/api/whatsapp/webhook/segredo", json=payload).json() == {"status": "duplicado"}
        assert len(fake.sent) == 1
    finally:
        settings.whatsapp_webhook_secret, settings.evolution_instance = saved
        set_client(None)
