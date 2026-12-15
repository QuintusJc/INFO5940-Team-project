"""Local dietary preferences file (C-24): the only file the app writes (NFR-1.7)."""

from __future__ import annotations

import contextlib
import json
import os
import tempfile
from pathlib import Path

from pydantic import ValidationError

from receiptchef.domain.models import DietaryPreferences, PreferencesFile
from receiptchef.domain.results import PreferencesLoadResult


class PreferencesStore:
    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> PreferencesLoadResult:
        """missing / ok / corrupt; never raises (BR-P6)."""
        try:
            raw = self.path.read_bytes()
        except FileNotFoundError:
            return PreferencesLoadResult(status="missing")
        except OSError:
            return PreferencesLoadResult(status="corrupt")
        try:
            stored = PreferencesFile.model_validate_json(raw)
        except (ValidationError, ValueError, UnicodeDecodeError):
            return PreferencesLoadResult(status="corrupt")
        return PreferencesLoadResult(status="ok", preferences=stored.preferences)

    def save(self, prefs: DietaryPreferences) -> None:
        """Write atomically: temporary file in the same folder, then replace (BR-P5)."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = PreferencesFile(preferences=prefs).model_dump(mode="json")
        payload["preferences"]["options"] = sorted(payload["preferences"]["options"])
        fd, temp_name = tempfile.mkstemp(
            dir=self.path.parent, prefix=".preferences-", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, ensure_ascii=False)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_name, self.path)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(temp_name)
            raise

    def clear(self) -> None:
        """Delete the file; no error if it is already gone (BR-P8)."""
        self.path.unlink(missing_ok=True)
