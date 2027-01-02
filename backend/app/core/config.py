from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    document_storage_dir: Path = BACKEND_DIR / "storage" / "documents"
    document_upload_max_mb: int = Field(default=2, ge=1, le=25)
    document_storage_quota_mb: int = Field(default=500, ge=10, le=10000)

    app_env: Literal["development", "test", "production"] = "development"
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    cors_origins: str = ""
    database_url: str
    redis_url: str
    jwt_secret: str = Field(min_length=24)
    jwt_expire_minutes: int = Field(default=60, ge=5, le=1440)
    root_email: str
    root_password: str = Field(min_length=8)
    dev_fixed_password_enabled: bool = False
    dev_fixed_password: str = Field(default="", min_length=8)
    dev_auto_prefill_password: bool = False
    mfa_enabled: bool = True
    mfa_required_for_root: bool = True
    force_first_login_password_set: bool = True
    show_root_login_link_on_school_login: bool = False
    session_cookie_name: str = "campusos_session"
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    auth_rate_limit_attempts: int = Field(default=5, ge=1, le=20)
    auth_rate_limit_window_seconds: int = Field(default=300, ge=30, le=3600)
    invitation_expiry_hours: int = Field(default=72, ge=1, le=720)

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @model_validator(mode="after")
    def enforce_environment_safety(self) -> "Settings":
        self.document_upload_max_mb = min(self.document_upload_max_mb, 2)
        if self.app_env != "development":
            self.dev_fixed_password_enabled = False
            self.dev_auto_prefill_password = False
            self.mfa_enabled = True
            self.mfa_required_for_root = True
            self.force_first_login_password_set = True
            self.show_root_login_link_on_school_login = False
            self.cookie_secure = self.app_env == "production"
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
