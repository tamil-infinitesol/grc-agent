"""Runtime configuration, loaded from environment variables and an optional .env file."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

DEFAULT_MODEL = "gemini-2.5-flash"
GLOBAL_HOME = Path.home() / ".grc-agent"


class ConfigError(RuntimeError):
    """Raised when required configuration (such as the API key) is missing."""


@dataclass(frozen=True)
class Settings:
    api_key: str | None
    model: str
    knowledge_dir: Path
    output_dir: Path
    profile_path: Path
    temperature: float

    def require_key(self) -> str:
        if not self.api_key:
            raise ConfigError(
                "GEMINI_API_KEY is not set. Copy .env.example to .env and add your key, "
                "or export GEMINI_API_KEY in your shell."
            )
        return self.api_key


def _resolve_knowledge_dir(base: Path) -> Path:
    if env_dir := os.getenv("GRC_KNOWLEDGE_DIR"):
        return Path(env_dir)
    local_dir = base / "knowledge"
    if local_dir.is_dir():
        return local_dir
    bundled_dir = Path(sys.prefix) / "share" / "grc-agent" / "knowledge"
    if bundled_dir.is_dir():
        return bundled_dir
    return local_dir


def _resolve_profile_path(base: Path) -> Path:
    if env_path := os.getenv("GRC_PROFILE_PATH"):
        return Path(env_path)
    local_profile = base / ".grc" / "org_profile.yaml"
    if local_profile.exists() or (base / ".grc").is_dir():
        return local_profile
    return GLOBAL_HOME / "org_profile.yaml"


def load_settings(base_dir: Path | None = None) -> Settings:
    base = Path(base_dir or Path.cwd())
    load_dotenv(base / ".env", override=False)
    load_dotenv(GLOBAL_HOME / ".env", override=False)
    return Settings(
        api_key=os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"),
        model=os.getenv("GEMINI_MODEL", DEFAULT_MODEL),
        knowledge_dir=_resolve_knowledge_dir(base),
        output_dir=Path(os.getenv("GRC_OUTPUT_DIR", base / "output")),
        profile_path=_resolve_profile_path(base),
        temperature=float(os.getenv("GEMINI_TEMPERATURE", "0.3")),
    )
