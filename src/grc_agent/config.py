"""Runtime configuration, loaded from environment variables and an optional .env file."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

DEFAULT_MODEL = "gemini-2.5-flash"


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


def load_settings(base_dir: Path | None = None) -> Settings:
    base = Path(base_dir or Path.cwd())
    load_dotenv(base / ".env", override=False)
    return Settings(
        api_key=os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"),
        model=os.getenv("GEMINI_MODEL", DEFAULT_MODEL),
        knowledge_dir=Path(os.getenv("GRC_KNOWLEDGE_DIR", base / "knowledge")),
        output_dir=Path(os.getenv("GRC_OUTPUT_DIR", base / "output")),
        profile_path=Path(os.getenv("GRC_PROFILE_PATH", base / ".grc" / "org_profile.yaml")),
        temperature=float(os.getenv("GEMINI_TEMPERATURE", "0.3")),
    )
