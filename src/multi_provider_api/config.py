from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Multi-Provider LLM API Server"
    app_version: str = "0.1.0"
    app_env: str = "development"
    log_level: str = "INFO"

    default_provider: str = "ollama"

    ollama_base_url: str = "http://localhost:11434"
    ollama_default_model: str = "llama3.2:3b"

    gemini_api_key: str = ""
    gemini_default_model: str = "replace-with-supported-model"

    provider_timeout_seconds: int = 60

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
