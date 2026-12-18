from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./signalscout.db"
    auth_required: bool = False
    app_password: str = ""
    app_session_secret: str = ""
    session_cookie_secure: bool = False
    tavily_api_key: str = ""
    ollama_model: str = "qwen2.5:3b"
    ollama_host: str = "http://localhost:11434"
    ollama_timeout_seconds: float = 120.0
    extraction_provider_timeout_seconds: float = 60.0
    ollama_num_predict: int = 2048
    extraction_max_input_chars: int = 30000
    extraction_provider_order: str = "ollama,gemini,groq,openrouter"
    extraction_provider_retries: int = 2
    extraction_retry_base_seconds: float = 1.0
    extraction_retry_max_seconds: float = 20.0
    extraction_min_interval_seconds: float = 1.0
    extraction_gemini_min_interval_seconds: float = 12.0
    extraction_groq_min_interval_seconds: float = 2.0
    extraction_openrouter_min_interval_seconds: float = 3.0
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-20b"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    openrouter_api_key: str = ""
    openrouter_model: str = "liquid/lfm-3-1.7b:free"
    request_timeout_seconds: float = 10.0
    max_source_chars: int = 200_000

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
