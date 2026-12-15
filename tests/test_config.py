"""Settings (BR-C1, U1-D6 to D9, U1-D20)."""

from __future__ import annotations

from pathlib import Path

import pytest

from receiptchef.infra.config import PROJECT_ROOT, load_settings


def test_missing_key_is_none() -> None:
    assert load_settings().api_key is None


@pytest.mark.parametrize("value", ["", "   ", "your_api_key_here"])
def test_placeholder_key_is_missing(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", value)
    assert load_settings().api_key is None


def test_key_is_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-secret-123")
    settings = load_settings()
    assert settings.api_key is not None
    assert settings.api_key.get_secret_value() == "sk-test-secret-123"
    assert "sk-test-secret-123" not in repr(settings)
    assert "sk-test-secret-123" not in str(settings)


def test_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("RECEIPTCHEF_PREFERENCES_PATH")
    settings = load_settings()
    assert settings.model == "claude-sonnet-5-5"
    assert settings.effort == "low"
    assert settings.preferences_path == PROJECT_ROOT / ".receiptchef" / "preferences.json"


def test_overrides(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("RECEIPTCHEF_MODEL", "claude-haiku-5-5")
    monkeypatch.setenv("RECEIPTCHEF_EFFORT", "HIGH")
    monkeypatch.setenv("RECEIPTCHEF_PREFERENCES_PATH", str(tmp_path / "p.json"))
    settings = load_settings()
    assert (settings.model, settings.effort) == ("claude-haiku-5-5", "high")
    assert settings.preferences_path == tmp_path / "p.json"


def test_unknown_effort_falls_back_to_low(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RECEIPTCHEF_EFFORT", "max")
    assert load_settings().effort == "low"


def test_dotenv_file_is_read_but_environment_wins(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    env = tmp_path / ".env"
    env.write_text("ANTHROPIC_API_KEY=from-file\nRECEIPTCHEF_MODEL=from-file-model\n")
    monkeypatch.setenv("RECEIPTCHEF_DOTENV_PATH", str(env))
    monkeypatch.setenv("RECEIPTCHEF_MODEL", "from-env")
    settings = load_settings()
    assert settings.api_key is not None and settings.api_key.get_secret_value() == "from-file"
    assert settings.model == "from-env"
