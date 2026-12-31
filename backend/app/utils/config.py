"""Application configuration loaded from environment variables."""
from functools import lru_cache
import os
from pathlib import Path
from typing import List
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from pydantic_settings import BaseSettings, SettingsConfigDict


IS_VERCEL = bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"))
if IS_VERCEL:
    os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
BACKEND_DIR = BASE_DIR / "backend"
REPORTS_DIR = Path("/tmp/reports") if IS_VERCEL else (BASE_DIR / "reports")
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def _default_db_url() -> str:
    for env_key in ("POSTGRES_URL", "POSTGRES_URL_NON_POOLING"):
        val = os.environ.get(env_key)
        if val and val.strip():
            return val.strip()
    if IS_VERCEL:
        return "sqlite:////tmp/rgpv_results.db"
    return f"sqlite:///{BACKEND_DIR / 'rgpv_results.db'}"


_UNSUPPORTED_LIBPQ_PARAMS = {"supa", "pgbouncer", "connection_limit"}


def normalize_database_url(url: str) -> str:
    """Ensure SQLAlchemy 2.0 + psycopg2 compatibility with Supabase/Heroku/Render Postgres URLs."""
    if not url or not url.strip():
        return _default_db_url()
    cleaned = url.strip()
    if cleaned.startswith("postgres://"):
        cleaned = "postgresql://" + cleaned[len("postgres://"):]
    if cleaned.startswith("postgresql://"):
        parts = urlsplit(cleaned)
        if parts.query:
            filtered = [
                (k, v)
                for k, v in parse_qsl(parts.query, keep_blank_values=True)
                if k.lower() not in _UNSUPPORTED_LIBPQ_PARAMS
            ]
            cleaned = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(filtered), parts.fragment))
    return cleaned


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "RGPV Student Result Analysis System"
    APP_ENV: str = "production" if IS_VERCEL else "development"
    DEBUG: bool = False

    # Use PostgreSQL (Supabase / Neon / Render) in production; falls back to SQLite when unset.
    DATABASE_URL: str = _default_db_url()

    JWT_SECRET_KEY: str = "dev-only-change-in-production-rgpv-result-analytics-secret-key-2026"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 120

    SEED_SYNTHETIC_DATA: bool = False
    MAX_UPLOAD_SIZE_MB: int = 10
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000"

    @property
    def normalized_database_url(self) -> str:
        return normalize_database_url(self.DATABASE_URL)

    @property
    def database_engine(self) -> str:
        return "postgresql" if self.normalized_database_url.startswith("postgresql") else "sqlite"

    @property
    def ephemeral_storage_warning(self) -> bool:
        return IS_VERCEL and self.database_engine == "sqlite"

    @property
    def cors_origins_list(self) -> List[str]:
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        vercel_url = os.environ.get("VERCEL_URL")
        if vercel_url:
            origins.append(f"https://{vercel_url}")
        return list(dict.fromkeys(origins))

    @property
    def max_upload_size_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
