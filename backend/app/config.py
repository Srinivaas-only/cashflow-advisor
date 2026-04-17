"""
Centralised app configuration.
Loads from environment (.env in dev) via pydantic-settings.
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed settings. All env vars flow through here."""

    # Z.AI GLM
    zai_api_key: str = "set-me-in-env"
    zai_base_url: str = "https://api.z.ai/api/paas/v4"
    zai_model: str = "glm-4.6"

    # App
    app_env: str = "development"
    log_level: str = "INFO"
    cors_allow_origins: str = "http://localhost:3000"

    # Database
    database_url: str = "sqlite:///./cashflow.db"

    # GLM behaviour — tunable knobs, all documented in PRD §4.3
    glm_temperature: float = 0.3
    glm_max_tokens: int = 1500
    glm_timeout_seconds: int = 30
    glm_max_input_chars: int = 12000   # truncation threshold
    glm_cache_ttl_seconds: int = 3600

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_allow_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    """Cached singleton. Use this in FastAPI `Depends(get_settings)`."""
    return Settings()
