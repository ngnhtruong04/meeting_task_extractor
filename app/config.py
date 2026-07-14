"""Application configuration helpers."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import os

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=False)


def _get_int_env(name: str, default: int) -> int:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default
    try:
        return int(raw_value)
    except ValueError:
        return default


def _get_bool_env(name: str, default: bool = False) -> bool:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default
    return raw_value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True, slots=True)
class Settings:
    """Central application settings loaded from environment variables."""

    app_name: str = os.getenv("APP_NAME", "Meeting Notes Task Extractor")
    app_description: str = os.getenv(
        "APP_DESCRIPTION", "Extract action items from messy meeting notes."
    )
    app_version: str = os.getenv("APP_VERSION", "0.1.0")
    environment: str = os.getenv("ENVIRONMENT", "development")
    host: str = os.getenv("HOST", "127.0.0.1")
    port: int = _get_int_env("PORT", 8000)
    llm_base_url: str = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
    groq_api_key: str = os.getenv("GROQ_API_KEY", os.getenv("LLM_API_KEY", ""))
    model_name: str = os.getenv("MODEL_NAME", os.getenv("LLM_MODEL", "llama-3.3-70b-versatile"))
    llm_timeout_seconds: int = _get_int_env("LLM_TIMEOUT_SECONDS", 120)
    enable_json_mode: bool = _get_bool_env("ENABLE_JSON_MODE", False)
    max_notes_chars: int = _get_int_env("MAX_NOTES_CHARS", 12000)
    default_priority: str = os.getenv("DEFAULT_PRIORITY", "Medium")
    templates_dir: Path = BASE_DIR / "app" / "templates"
    static_dir: Path = BASE_DIR / "app" / "static"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance for dependency injection."""

    return Settings()
