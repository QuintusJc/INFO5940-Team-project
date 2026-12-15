"""Preferences file: TP-1 (round-trip), TP-3 (never raises), BR-P5 to BR-P8."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from receiptchef.domain.models import DietaryOption, DietaryPreferences
from receiptchef.infra.preferences_store import PreferencesStore
from tests.strategies import dietary_preferences


@given(dietary_preferences())
def test_save_then_load_round_trip(prefs: DietaryPreferences) -> None:
    with tempfile.TemporaryDirectory() as folder:
        store = PreferencesStore(Path(folder) / "nested" / "preferences.json")
        store.save(prefs)
        result = store.load()
        assert result.status == "ok"
        assert result.preferences == prefs


@given(st.binary(max_size=300))
def test_load_never_raises_on_any_bytes(data: bytes) -> None:
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "preferences.json"
        path.write_bytes(data)
        assert PreferencesStore(path).load().status in {"ok", "corrupt"}


def test_missing_file(tmp_path: Path) -> None:
    assert PreferencesStore(tmp_path / "none.json").load().status == "missing"


def test_other_version_is_corrupt(tmp_path: Path) -> None:
    path = tmp_path / "p.json"
    path.write_text(json.dumps({"schema_version": 2, "preferences": {"onboarding_state": "none"}}))
    assert PreferencesStore(path).load().status == "corrupt"


def test_directory_in_place_of_file_is_corrupt(tmp_path: Path) -> None:
    path = tmp_path / "p.json"
    path.mkdir()
    assert PreferencesStore(path).load().status == "corrupt"


def test_file_format_is_sorted_and_versioned(tmp_path: Path) -> None:
    store = PreferencesStore(tmp_path / "p.json")
    store.save(
        DietaryPreferences(
            options=frozenset({DietaryOption.PEANUTS, DietaryOption.HALAL}),
            onboarding_state="saved",
        )
    )
    data = json.loads((tmp_path / "p.json").read_text())
    assert data["schema_version"] == 1
    assert data["preferences"]["options"] == ["halal", "peanuts"]
    assert [p.name for p in tmp_path.iterdir()] == ["p.json"]  # no temporary file left


def test_save_overwrites_corrupt_file(tmp_path: Path) -> None:
    path = tmp_path / "p.json"
    path.write_text("{not json")
    store = PreferencesStore(path)
    store.save(DietaryPreferences(onboarding_state="skipped"))
    assert store.load().status == "ok"


def test_clear(tmp_path: Path) -> None:
    store = PreferencesStore(tmp_path / "p.json")
    store.clear()  # absent: no error
    store.save(DietaryPreferences(onboarding_state="none"))
    store.clear()
    assert store.load().status == "missing"
