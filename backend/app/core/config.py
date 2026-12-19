from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Scientific Paper Recommender API"
    app_env: Literal["development", "test", "production"] = "development"
    api_prefix: str = "/api/v1"
    app_origin: str = "http://127.0.0.1:5173"
    database_url: str = "postgresql+psycopg://spr:spr@localhost:5432/spr"

    session_cookie_name: str | None = None
    session_cookie_secure: bool | None = None
    session_idle_minutes: int = Field(default=30, ge=1)
    session_absolute_hours: int = Field(default=24, ge=1)
    pre_auth_cookie_name: str = "spr_csrf"
    pre_auth_cookie_seconds: int = Field(default=600, ge=60)

    password_min_length: int = Field(default=12, ge=8)
    password_max_length: int = Field(default=128, ge=16)
    admin_emails: str = ""

    recommender_mode: Literal["mock", "hybrid"] = "mock"
    model_artifact_path: str | None = None

    @property
    def secure_cookie(self) -> bool:
        if self.session_cookie_secure is not None:
            return self.session_cookie_secure
        return self.app_env == "production"

    @property
    def cookie_name(self) -> str:
        if self.session_cookie_name:
            return self.session_cookie_name
        return "__Host-session" if self.secure_cookie else "spr_session"

    @property
    def admin_email_set(self) -> set[str]:
        return {
            email.strip().lower()
            for email in self.admin_emails.split(",")
            if email.strip()
        }

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
