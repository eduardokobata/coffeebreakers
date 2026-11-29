class NotFound(LookupError):
    """Recurso inexistente (vira HTTP 404). Não usar LookupError genérico: KeyError também é um."""


class UsageLimitReached(Exception):
    """Teto diário de uso atingido (gancho para menores; desligado por padrão)."""

    code = "limite_diario"

    def __init__(self, cap_minutes: int):
        super().__init__(f"Você já estudou {cap_minutes} minutos hoje. Que tal uma pausa? Volte amanhã!")
        self.cap_minutes = cap_minutes
