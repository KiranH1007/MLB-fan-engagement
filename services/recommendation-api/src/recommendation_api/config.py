"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed service settings with safe defaults.

    Attributes:
        app_name: Service display name used in OpenAPI metadata.
        environment: Deployment environment (e.g. ``dev``, ``staging``, ``prod``).
        index_path: Optional path to a JSON recommendation index artifact.
        allow_sample_data: Whether to fall back to built-in demo data when
            ``index_path`` is unset or missing.
        default_limit: Default number of recommendations returned.
        max_limit: Upper bound for requested recommendation count.
        request_timeout_seconds: Soft timeout budget enforced on upstream I/O.
        cors_origins: Comma-separated allowed CORS origins.
        max_posts: FIFO eviction cap for in-memory ArenaClub victory-stat posts.
        max_users_follows: LRU eviction cap for tracked user follow sets.
        max_follows_per_user: Maximum clubs a single fan may follow.
    """

    model_config = SettingsConfigDict(env_prefix="REC_API_", case_sensitive=False)

    app_name: str = "ArenaClub Fan Engagement API"
    environment: str = "prod"
    index_path: Path | None = None
    polls_db_path: Path = Path("artifacts/arenaclub.db")
    allow_sample_data: bool = True
    default_limit: int = Field(default=10, ge=1, le=50)
    max_limit: int = Field(default=50, ge=1, le=100)
    request_timeout_seconds: float = Field(default=5.0, gt=0.1, le=30.0)
    cors_origins: str = ""
    max_posts: int = Field(default=5000, ge=1, le=50000)
    max_users_follows: int = Field(default=5000, ge=1, le=50000)
    max_follows_per_user: int = Field(default=100, ge=1, le=500)
