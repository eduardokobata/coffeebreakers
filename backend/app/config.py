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

    placement_total: int = 32
    placement_quick_total: int = 10

    # Ganchos de limite de uso (0 = desligado). Ex.: DAILY_MINUTES_CAP=60, BREAK_REMINDER_MINUTES=20
    daily_minutes_cap: int = 0
    break_reminder_minutes: int = 0

    diag_max_questions: int = 6
    diag_max_depth: int = 3


@lru_cache
def get_settings() -> Settings:
    return Settings()
