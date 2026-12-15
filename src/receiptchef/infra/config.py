"""Configuration (C-21): API key, model, effort, preferences location."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, SecretStr

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_MODEL = "claude-sonnet-5-5"
KEY_PLACEHOLDERS = frozenset({"", "your_api_key_here"})

Effort = Literal["low", "medium", "high"]
_EFFORTS: tuple[Effort, ...] = ("low", "medium", "high")


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    api_key: SecretStr | None  # SecretStr: never shown by repr or str (U1-D9)
    model: str = DEFAULT_MODEL
    effort: Effort = "low"
    preferences_path: Path


def _clean(value: str | None) -> str:
    return (value or "").strip()


def load_settings() -> Settings:
    """Read settings from the environment, after loading the project `.env` (BR-C1, U1-D20)."""
    dotenv_path = Path(_clean(os.environ.get("RECEIPTCHEF_DOTENV_PATH")) or PROJECT_ROOT / ".env")
    if dotenv_path.is_file():
        load_dotenv(dotenv_path, override=False)

    key = _clean(os.environ.get("ANTHROPIC_API_KEY"))
    effort = _clean(os.environ.get("RECEIPTCHEF_EFFORT")).lower()
    prefs = _clean(os.environ.get("RECEIPTCHEF_PREFERENCES_PATH"))
    return Settings(
        api_key=None if key in KEY_PLACEHOLDERS else SecretStr(key),
        model=_clean(os.environ.get("RECEIPTCHEF_MODEL")) or DEFAULT_MODEL,
        effort=effort if effort in _EFFORTS else "low",
        preferences_path=Path(prefs)
        if prefs
        else PROJECT_ROOT / ".receiptchef" / "preferences.json",
    )
