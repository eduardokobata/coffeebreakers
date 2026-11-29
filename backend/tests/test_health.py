from app.config import get_settings
from app.main import health


def test_health():
    assert health()["status"] == "ok"


def test_health_only_exposes_whatsapp_configuration_state():
    settings = get_settings()
    fields = ("evolution_base_url", "evolution_api_key", "evolution_instance", "whatsapp_webhook_secret")
    previous = {field: getattr(settings, field) for field in fields}
    try:
        for field in fields:
            setattr(settings, field, "segredo-de-teste")
        payload = health()
        assert payload["whatsapp"] == {"configured": True}
        assert all("segredo-de-teste" not in str(value) for value in payload.values())
    finally:
        for field, value in previous.items():
            setattr(settings, field, value)
