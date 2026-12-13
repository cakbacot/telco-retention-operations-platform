"""Konfigurasi aplikasi berbasis environment variable dengan nilai default aman untuk localhost."""
import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent


def _resolve_path(raw: str) -> Path:
    p = Path(raw)
    return p if p.is_absolute() else (BACKEND_ROOT / p).resolve()


@dataclass(frozen=True)
class Settings:
    app_env: str
    app_title: str
    database_path: Path
    model_path: Path
    secret_key: str
    token_ttl_hours: int
    max_batch_rows: int
    cors_origins: list[str]
    auto_seed: bool


def load_settings() -> Settings:
    origins_raw = os.getenv("CORS_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000")
    return Settings(
        app_env=os.getenv("APP_ENV", "development"),
        app_title=os.getenv("APP_TITLE", "RetainOps — Telco Retention & Churn Operations"),
        database_path=_resolve_path(os.getenv("DATABASE_PATH", "data/retainops.db")),
        model_path=_resolve_path(os.getenv("MODEL_PATH", "model/churn_model.pth")),
        secret_key=os.getenv("SECRET_KEY", "retainops-dev-local-hmac-key-do-not-use-in-prod"),
        token_ttl_hours=int(os.getenv("TOKEN_TTL_HOURS", "12")),
        max_batch_rows=int(os.getenv("MAX_BATCH_ROWS", "500")),
        cors_origins=[o.strip() for o in origins_raw.split(",") if o.strip()],
        auto_seed=os.getenv("AUTO_SEED", "true").lower() in {"1", "true", "yes"},
    )
