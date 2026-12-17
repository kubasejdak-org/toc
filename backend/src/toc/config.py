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
    # Built frontend served by the backend (the image sets it). Unset in development, where Vite serves the UI.
    frontend_dist_dir: Path | None = None
    # Version from `git describe`, passed in at image build time (D-016). Unset: ask git, else "<package>+unknown".
    version: str | None = None
    # CHANGELOG.md shown in the UI. Unset: the repository's file next to `backend/`.
    changelog_path: Path = Path(__file__).resolve().parents[3] / "CHANGELOG.md"
    # Create sample content in an empty workspace at startup (D-017). Never touches a workspace that has content.
    demo_data: bool = False
    # Development-only shortcut replacing Cloudflare Access verification. Never valid in production.
    dev_auth_bypass: bool = False

    @model_validator(mode="after")
    def _forbid_bypass_outside_dev(self) -> "Settings":
        if self.dev_auth_bypass and self.env == AppEnv.PRODUCTION:
            raise ValueError("TOC_DEV_AUTH_BYPASS must not be enabled when TOC_ENV=production")
        return self
