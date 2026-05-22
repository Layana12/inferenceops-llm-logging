from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "InferenceOps"
    environment: str = "local"
    database_url: str = "postgresql+psycopg://postgres:postgres@postgres:5432/inferenceops"
    redis_url: str = "redis://redis:6379/0"
    cors_origins: str = "*"
    default_provider: str = "openai"
    default_model: str = "gpt-4.1-mini"
    openai_api_key: str | None = None
    openai_base_url: str | None = None
    deepseek_api_key: str | None = None
    deepseek_base_url: str = "https://api.deepseek.com"
    grok_api_key: str | None = None
    grok_base_url: str = "https://api.x.ai/v1"
    anthropic_api_key: str | None = None
    gemini_api_key: str | None = None
    gemini_fallback_models: str = "gemini-2.0-flash,gemini-2.0-flash-lite,gemini-flash-lite-latest,gemini-3.1-flash-lite"
    google_api_key: str | None = None
    request_timeout_seconds: int = 45
    log_input_chars: int = 500
    log_output_chars: int = 500

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
