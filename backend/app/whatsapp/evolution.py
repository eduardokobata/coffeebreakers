import httpx

from app.config import get_settings


class EvolutionClient:
    def send_text(self, recipient: str, text: str) -> str | None:
        settings = get_settings()
        if not all((settings.evolution_base_url, settings.evolution_api_key, settings.evolution_instance)):
            raise RuntimeError("Evolution API não está configurada")
        response = httpx.post(
            f"{settings.evolution_base_url.rstrip('/')}/message/sendText/{settings.evolution_instance}",
            headers={"apikey": settings.evolution_api_key}, json={"number": recipient, "text": text}, timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        return data.get("key", {}).get("id") or data.get("messageId")


_client: EvolutionClient | None = None


def get_client() -> EvolutionClient:
    global _client
    if _client is None:
        _client = EvolutionClient()
    return _client


def set_client(client: EvolutionClient | None) -> None:
    global _client
    _client = client
