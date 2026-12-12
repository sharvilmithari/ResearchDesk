from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent
PROJECT_ROOT = BACKEND_ROOT.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), str(PROJECT_ROOT / ".env.local")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    app_name: str = "ResearchDesk"
    app_version: str = "0.1.0"
    app_env: str = Field(default="development", alias="APP_ENV")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    cors_origins_raw: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000",
        alias="CORS_ORIGINS",
    )
    paid_research_enabled: bool = Field(default=False, alias="PAID_RESEARCH_ENABLED")
    research_enabled: bool = Field(default=True, alias="RESEARCH_ENABLED")
    daily_research_limit: int = Field(default=5, ge=1, alias="DAILY_RESEARCH_LIMIT")
    global_daily_limit: int = Field(default=25, ge=1, alias="GLOBAL_DAILY_LIMIT")
    global_concurrency: int = Field(default=3, ge=1, alias="GLOBAL_CONCURRENCY")
    daily_budget_usd: float = Field(default=1, ge=0, alias="DAILY_BUDGET_USD")
    paid_run_reservation_usd: float = Field(default=0.25, gt=0, alias="PAID_RUN_RESERVATION_USD")
    apify_max_charge_usd: float = Field(default=0.04, gt=0, alias="APIFY_MAX_CHARGE_USD")
    job_timeout_seconds: int = Field(default=180, ge=20, le=900, alias="JOB_TIMEOUT_SECONDS")

    # Database
    database_url: str = Field(
        default=f"sqlite:///{(PROJECT_ROOT / 'data' / 'researchdesk.db').as_posix()}",
        alias="DATABASE_URL",
    )

    database_url_unpooled: Optional[str] = Field(default=None, alias="DATABASE_URL_UNPOOLED")
    neon_auth_base_url: Optional[str] = Field(default=None, alias="NEON_AUTH_BASE_URL")
    neon_auth_jwks_url: Optional[str] = Field(default=None, alias="NEON_AUTH_JWKS_URL")

    # LLM Provider
    llm_provider: str = Field(default="gemini", alias="LLM_PROVIDER")
    gemini_api_key: Optional[str] = Field(default=None, alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-flash", alias="GEMINI_MODEL")

    # External Integrations
    apify_api_token: Optional[str] = Field(default=None, alias="APIFY_API_TOKEN")
    apify_actor_id: str = Field(default="apidojo/tweet-scraper", alias="APIFY_ACTOR_ID")
    tavily_api_key: Optional[str] = Field(default=None, alias="TAVILY_API_KEY")
    exa_api_key: Optional[str] = Field(default=None, alias="EXA_API_KEY")

    pdf_font_path: Optional[str] = Field(default=None, alias="PDF_FONT_PATH")

    # Cost & Safety Guardrails
    max_search_results: int = Field(default=10, ge=1, le=50, alias="MAX_SEARCH_RESULTS")
    max_social_posts: int = Field(default=50, ge=1, le=500, alias="MAX_SOCIAL_POSTS")
    max_agent_iterations: int = Field(default=4, ge=1, le=10, alias="MAX_AGENT_ITERATIONS")
    request_timeout_seconds: int = Field(default=30, ge=5, le=120, alias="REQUEST_TIMEOUT_SECONDS")
    require_approval_above_items: int = Field(default=100, ge=10, alias="REQUIRE_APPROVAL_ABOVE_ITEMS")

    @field_validator("database_url", "database_url_unpooled")
    @classmethod
    def normalize_database_url(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        # A value pasted into a hosting dashboard can retain its dotenv quotes.
        value = value.strip()
        if len(value) >= 2 and value[0] in ("'", '"') and value[-1] == value[0]:
            value = value[1:-1].strip()
        return value

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.cors_origins_raw.split(",") if o.strip()]

    @property
    def data_dir(self) -> Path:
        return PROJECT_ROOT / "data"

    @property
    def uses_postgres(self) -> bool:
        return self.database_url.startswith(("postgresql://", "postgres://"))

    @property
    def uses_neon_auth(self) -> bool:
        return self.uses_postgres and bool(self.neon_auth_base_url or self.neon_auth_jwks_url)

    @property
    def sqlite_path(self) -> Path:
        if self.database_url.startswith("sqlite:///"):
            raw_path = self.database_url.replace("sqlite:///", "", 1)
            p = Path(raw_path)
            return p if p.is_absolute() else (PROJECT_ROOT / p)
        return PROJECT_ROOT / "data" / "researchdesk.db"

    def research_settings(self) -> "Settings":
        if self.paid_research_enabled:
            return self
        return self.model_copy(update=dict.fromkeys(
            ("tavily_api_key", "exa_api_key", "apify_api_token", "gemini_api_key")
        ))


@lru_cache
def get_settings() -> Settings:
    return Settings()
