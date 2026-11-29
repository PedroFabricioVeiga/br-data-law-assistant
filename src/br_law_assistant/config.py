"""Settings from environment variables (.env is loaded when present)."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str
    database_url: str
    embedding_model: str = "gemini-embedding-001"
    embedding_dimensions: int = 768


def load_settings() -> Settings:
    load_dotenv()
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise SystemExit("GEMINI_API_KEY is not set. Copy .env.example to .env and fill it in.")
    return Settings(
        gemini_api_key=key,
        database_url=os.environ.get("DATABASE_URL", "postgresql://lawbot:lawbot@localhost:5433/lawbot"),
    )
