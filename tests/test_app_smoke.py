"""App shell smoke tests with Streamlit AppTest (U1-D15; integration checkpoint 1).

US-TRU-01 Scenario 1, US-ONB-01 Scenarios 1-3, US-ONB-02 Scenarios 1 and 4, US-ONB-03 Scenario 2.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "src" / "receiptchef" / "app.py")


def run_app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    assert not at.exception, at.exception
    return at


def texts(at: AppTest) -> str:
    parts = [e.value for e in at.markdown] + [e.value for e in at.title]
    parts += (
        [e.value for e in at.error] + [e.value for e in at.warning] + [e.value for e in at.info]
    )
    return "\n".join(str(p) for p in parts)


@pytest.fixture
def with_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-not-real")


def prefs_path() -> Path:
    return Path(os.environ["RECEIPTCHEF_PREFERENCES_PATH"])


def test_missing_key_shows_setup_message() -> None:
    at = run_app()
    assert "ReceiptChef needs an Anthropic API key" in texts(at)
    assert ".env.example" in texts(at)
    assert len(at.checkbox) == 0  # no onboarding, no pages


@pytest.mark.usefixtures("with_key")
def test_key_never_shown() -> None:
    at = run_app()
    assert "sk-test-not-real" not in texts(at)


@pytest.mark.usefixtures("with_key")
def test_first_launch_save_then_main_pages() -> None:
    at = run_app()
    assert "Welcome to ReceiptChef" in texts(at)
    assert len(at.checkbox) == 11
    at.checkbox(key="onboarding_peanuts").check()
    at.checkbox(key="onboarding_halal").check()
    at.button(key="onboarding_save").click().run()
    assert not at.exception
    saved = json.loads(prefs_path().read_text())
    assert saved["preferences"]["options"] == ["halal", "peanuts"]
    assert "Generator" in texts(at)  # default main page


@pytest.mark.usefixtures("with_key")
@pytest.mark.parametrize(
    ("button", "state"), [("onboarding_none", "none"), ("onboarding_skip", "skipped")]
)
def test_none_or_skip_is_saved(button: str, state: str) -> None:
    at = run_app()
    at.button(key=button).click().run()
    assert json.loads(prefs_path().read_text())["preferences"]["onboarding_state"] == state
    assert "Welcome to ReceiptChef" not in texts(run_app())  # next launch skips onboarding


@pytest.mark.usefixtures("with_key")
def test_corrupt_file_shows_message_and_onboarding() -> None:
    prefs_path().parent.mkdir(parents=True, exist_ok=True)
    prefs_path().write_text("{broken")
    at = run_app()
    assert "could not be loaded" in texts(at)
    assert "Welcome to ReceiptChef" in texts(at)


def settings_script() -> None:
    import os
    from pathlib import Path

    from receiptchef.domain.results import PipelineResult
    from receiptchef.infra.preferences_store import PreferencesStore
    from receiptchef.ui.pages import settings
    from receiptchef.ui.session import SessionStore

    prefs_store = PreferencesStore(Path(os.environ["RECEIPTCHEF_PREFERENCES_PATH"]))
    store = SessionStore()
    loaded = prefs_store.load()
    store.set_dietary(loaded.preferences)
    if os.environ.get("TEST_PLAN_SHOWN") and store.current_result() is None:
        store.push_result(PipelineResult(status="insufficient_ingredients"))
    settings.render(store, prefs_store)


def write_saved_prefs() -> None:
    prefs_path().parent.mkdir(parents=True, exist_ok=True)
    prefs_path().write_text(
        json.dumps(
            {
                "schema_version": 1,
                "preferences": {
                    "options": ["halal", "peanuts"],
                    "other_text": None,
                    "onboarding_state": "saved",
                },
            }
        )
    )


def run_settings() -> AppTest:
    at = AppTest.from_function(settings_script, default_timeout=30)
    at.run()
    assert not at.exception, at.exception
    return at


def test_settings_edit_with_plan_shows_old_plan_note(monkeypatch: pytest.MonkeyPatch) -> None:
    """US-ONB-03 Scenarios 1 and 3."""
    monkeypatch.setenv("TEST_PLAN_SHOWN", "1")
    write_saved_prefs()
    at = run_settings()
    assert "Saved preferences: Peanuts, Halal" in texts(at)
    at.checkbox(key="settings_halal").uncheck()
    at.checkbox(key="settings_dairy").check()
    at.button(key="settings_save").click().run()
    assert not at.exception
    saved = json.loads(prefs_path().read_text())["preferences"]
    assert saved["options"] == ["dairy", "peanuts"]
    assert "previous preferences" in texts(at)


def test_settings_clear_needs_confirmation() -> None:
    """US-ONB-03 Scenario 2; BR-P8."""
    write_saved_prefs()
    at = run_settings()
    at.button(key="settings_clear").click().run()
    assert prefs_path().exists()  # first click only asks
    at.button(key="settings_clear_yes").click().run()
    assert not at.exception
    assert not prefs_path().exists()


@pytest.mark.usefixtures("with_key")
def test_after_clear_next_launch_shows_onboarding() -> None:
    write_saved_prefs()
    assert "Welcome to ReceiptChef" not in texts(run_app())
    prefs_path().unlink()
    assert "Welcome to ReceiptChef" in texts(run_app())
