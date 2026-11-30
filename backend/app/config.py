from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./dev.sqlite3"
    auto_seed: bool = True  # carrega o seed se o banco estiver vazio ao subir a API

    llm_provider: str = "mock"
    ocr_provider: str = "mock"
    anthropic_api_key: str = ""
    llm_model: str = ""
    # Gemini (Google AI Studio): LLM_PROVIDER=gemini + GEMINI_API_KEY
    gemini_api_key: str = ""
    # modelos de reserva, separados por vírgula, tentados em ordem se o principal falhar ou demorar
    gemini_fallback_models: str = "gemini-3.5-flash,gemini-3.5-flash-lite"
    llm_timeout_seconds: float = 40.0

    # Tira-dúvidas com IA depois de um erro (POST /api/tutor). Limite de perguntas do aluno por questão.
    tutor_enabled: bool = True
    tutor_max_messages: int = 8
    # Tempo limite por modelo no tira-dúvidas (conversa ao vivo). Estourou: tenta a reserva ou usa a explicação guiada.
    tutor_timeout_seconds: float = 12.0

    # Geração de rascunhos de questões (professor): máximo por pedido
    question_gen_max: int = 5

    # Acesso rápido às contas de teste do seed (tela de login), sem digitar senha.
    # Ambiente de desenvolvimento e testes apenas: QUICK_LOGIN_ENABLED=false em produção.
    quick_login_enabled: bool = True

    placement_total: int = 32
    placement_quick_total: int = 10

    # Ganchos de limite de uso (0 = desligado). Ex.: DAILY_MINUTES_CAP=60, BREAK_REMINDER_MINUTES=20
    daily_minutes_cap: int = 0
    break_reminder_minutes: int = 0

    diag_max_questions: int = 6
    diag_max_depth: int = 3

    whatsapp_pairing_ttl_minutes: int = 15
    evolution_base_url: str = ""
    evolution_api_key: str = ""
    evolution_instance: str = ""
    whatsapp_webhook_secret: str = ""

    @property
    def whatsapp_configured(self) -> bool:
        return all((
            self.evolution_base_url,
            self.evolution_api_key,
            self.evolution_instance,
            self.whatsapp_webhook_secret,
        ))


@lru_cache
def get_settings() -> Settings:
    return Settings()
