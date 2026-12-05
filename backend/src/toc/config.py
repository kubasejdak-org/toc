"""Application settings loaded from environment variables."""

from enum import StrEnum
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppEnv(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="TOC_")

    env: AppEnv = AppEnv.PRODUCTION
    workspace_dir: Path = Path("workspace")
    # Development-only shortcut replacing Cloudflare Access verification. Never valid in production.
    dev_auth_bypass: bool = False

    @model_validator(mode="after")
    def _forbid_bypass_outside_dev(self) -> "Settings":
        if self.dev_auth_bypass and self.env == AppEnv.PRODUCTION:
            raise ValueError("TOC_DEV_AUTH_BYPASS must not be enabled when TOC_ENV=production")
        return self
