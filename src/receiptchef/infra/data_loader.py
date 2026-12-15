"""Bundled data loading (C-25): generic load-and-validate helper; typed loaders build on it."""

from __future__ import annotations

from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, ValidationError

M = TypeVar("M", bound=BaseModel)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = PROJECT_ROOT / "data"
ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"


class DataFileError(Exception):
    """A bundled data file is missing or does not match its model."""

    def __init__(self, path: Path, reason: str) -> None:
        super().__init__(f"{path.name}: {reason}")
        self.path = path
        self.reason = reason


def load_json_model(path: Path, model: type[M]) -> M:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise DataFileError(path, "cannot be read") from exc
    try:
        return model.model_validate_json(raw)
    except (ValidationError, ValueError) as exc:
        raise DataFileError(path, "does not match the expected format") from exc
