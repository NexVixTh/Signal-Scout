from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./signalscout.db"
    tavily_api_key: str = ""
    ollama_model: str = "llama3.1"
    ollama_host: str = "http://localhost:11434"
    ollama_timeout_seconds: float = 300.0
    request_timeout_seconds: float = 10.0
    max_source_chars: int = 200_000

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
