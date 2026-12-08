import re
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    database_url: str = "postgresql+psycopg://rad:change-me@127.0.0.1:5432/rad"
    data_dir: Path = Path(".")
    cors_origins: list[str] = ["http://127.0.0.1:5173", "http://localhost:5173"]
    environment: Literal["development", "production"] = "development"
    semantic_required: bool = False
    embedding_cache_dir: Path = ROOT / ".local/embeddings"
    public_site_url: str = ""
    frontend_shell_path: Path = ROOT / "frontend/dist/index.html"
    rate_limit: int = Field(default=240, ge=1, le=1_000_000)
    rate_limit_backend: str = Field(default="memory", pattern=r"^(memory|proxy)$")
    offer_ttl_hours: int = Field(default=24, ge=1, le=168)
    retailer_domains: dict[str, list[str]] = Field(default_factory=dict)
    fx_auto_refresh: bool = False
    metis_api_key: SecretStr = SecretStr("")
    metis_model: str = "gpt-6-luna"
    metis_timeout_seconds: float = Field(default=15, ge=1, le=60)
    metis_generation_timeout_seconds: float = Field(default=30, ge=1, le=60)
    ai_input_token_budget: int = Field(default=64000, ge=1000, le=200000)
    ai_max_output_tokens: int = Field(default=4000, ge=32, le=8000)
    ai_max_calls_per_operation: int = Field(default=4, ge=1, le=8)
    ai_max_concurrency: int = Field(default=2, ge=1, le=16)
    ai_diagnostics_enabled: bool = True
    ai_observability_enabled: bool = True
    ai_trace_retention_days: int = Field(default=7, ge=1, le=30)
    evaluation_worker_enabled: bool = True
    evaluation_auto_contract: bool = True
    evaluation_calls_per_minute: int = Field(default=30, ge=1, le=120)
    evaluation_calls_per_day: int = Field(default=200, ge=1, le=1000)
    ai_hash_secret: SecretStr = SecretStr("")
    ai_proxy_secret: SecretStr = SecretStr("")
    ai_calls_per_minute: int = Field(default=12, ge=1, le=120)
    ai_calls_per_day: int = Field(default=100, ge=1, le=10000)
    ai_global_calls_per_day: int = Field(default=2000, ge=1, le=100000)
    ai_maintenance_seconds: int = Field(default=300, ge=30, le=86400)
    ai_image_refresh_batch: int = Field(default=0, ge=0, le=50)
    fx_refresh_seconds: int = Field(default=3600, ge=300, le=86400)
    fx_stale_hours: int = Field(default=24, ge=1, le=168)
    admin_session_hours: int = Field(default=12, ge=1, le=168)
    admin_cookie_secure: bool = False
    reference_usd_toman: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    reference_rate_at: datetime | None = None

    @field_validator('ai_proxy_secret')
    @classmethod
    def proxy_secret_format(cls, value):
        if value.get_secret_value() and not re.fullmatch(r'[A-Za-z0-9_-]{32,128}', value.get_secret_value()):
            raise ValueError('AI proxy secret must be 32–128 URL-safe characters')
        return value

    @property
    def resolved_data_dir(self) -> Path:
        return self.data_dir if self.data_dir.is_absolute() else ROOT / self.data_dir


@lru_cache
def get_settings() -> Settings:
    return Settings()


def validate_runtime(settings):
    if settings.public_site_url and settings.public_site_url.rstrip('/') not in settings.cors_origins:
        raise RuntimeError("public_site_url_must_match_configured_origin")
    if settings.environment == "production":
        if len(settings.ai_hash_secret.get_secret_value()) < 32:
            raise RuntimeError("production_ai_hash_secret_required")
        if not settings.admin_cookie_secure:
            raise RuntimeError("production_secure_cookies_required")
        def secure_origin(origin):
            try:
                url = urlsplit(origin)
                return (url.scheme == "https" and bool(url.hostname) and "*" not in origin
                        and not url.username and not url.password and not url.path
                        and not url.query and not url.fragment and url.port != 0)
            except ValueError:
                return False
        if not settings.cors_origins or not all(secure_origin(origin) for origin in settings.cors_origins):
            raise RuntimeError("production_explicit_origins_required")
        if settings.rate_limit_backend == "proxy" and not settings.ai_proxy_secret.get_secret_value():
            raise RuntimeError("production_proxy_secret_required")
        if (settings.ai_proxy_secret.get_secret_value()
                and settings.ai_proxy_secret.get_secret_value() == settings.ai_hash_secret.get_secret_value()):
            raise RuntimeError("production_distinct_security_secrets_required")
