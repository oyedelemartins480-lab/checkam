"""App settings, read from environment variables (or a .env file)."""
import os
import secrets
from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Checkam API"
    environment: str = "development"

    # Database: SQLite locally, Postgres (Supabase) in production.
    database_url: str = "sqlite:///./checkam.db"

    # True on hosts whose disk is wiped between runs (Vercel sets VERCEL=1).
    temporary_disk: bool = Field(default_factory=lambda: bool(os.getenv("VERCEL")))

    # Shown when a form can't take submissions yet.
    contact_email: str = "oyedelemartins65@gmail.com"

    # CORS: the web app's origin(s), comma separated.
    cors_origins: str = "http://localhost:3000"

    # Layer 1 - Google Safe Browsing (free key from Google Cloud console). Optional.
    google_safe_browsing_key: str = ""

    # Layer 4 - AI explainer via OpenRouter. Optional: without a key, template explanations are used.
    openrouter_api_key: str = ""
    openrouter_model: str = "meta-llama/llama-3.1-8b-instruct"

    # Network behaviour for resolving links (expanding short links, reading page titles).
    enable_network_checks: bool = True
    fetch_timeout_seconds: float = 4.0

    # Public API keys (comma separated). Keys get a higher rate limit than anonymous web traffic.
    api_keys: str = ""
    anon_rate_limit_per_minute: int = 30
    key_rate_limit_per_minute: int = 120

    # Admin token for reviewing reports and appeals.
    admin_token: str = "change-me"
    # Salt for hashing reporter IPs (anti-abuse only; raw IPs are never stored).
    hash_salt: str = "change-me-too"

    # Expert guardrail: don't name specific banks on the public Trends page until they've been warned.
    trends_show_brand_names: bool = False

    @model_validator(mode="after")
    def _prepare(self):
        url = self.database_url.strip()
        # Accept connection strings exactly as Supabase shows them.
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                url = "postgresql+psycopg://" + url[len(prefix):]
        if self.temporary_disk and (not url or url.startswith("sqlite")):
            url = "sqlite:////tmp/checkam.db"  # the only writable folder
        self.database_url = url
        if self.hash_salt in ("", "change-me-too"):
            self.hash_salt = secrets.token_hex(16)  # never hash IPs with a publicly known salt
        return self

    @property
    def keeps_data(self) -> bool:
        """False when reports, appeals and counts would be lost at the next restart."""
        return not (self.temporary_disk and self.database_url.startswith("sqlite"))

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def api_key_set(self) -> set[str]:
        return {k.strip() for k in self.api_keys.split(",") if k.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
