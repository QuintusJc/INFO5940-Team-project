"""(Could) Sample mode in the app (US-TRU-04 Scenarios 1-6, NR-S-1) with AppTest."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import anthropic
import pytest
from streamlit.testing.v1 import AppTest

from receiptchef.domain.models import DietaryOption, DietaryPreferences
from receiptchef.infra import llm_client

APP = str(Path(__file__).resolve().parents[1] / "src" / "receiptchef" / "app.py")
NO_DIET = DietaryPreferences(onboarding_state="none")
NO_BEEF = DietaryPreferences(options=frozenset({DietaryOption.NO_BEEF}), onboarding_state="saved")


def _page() -> None:
    import os
    from pathlib import Path

    import streamlit as st

    from receiptchef.infra.data_loader import (
        load_dietary_terms,
        load_reference_recipes,
        load_sample_responses,
    )
    from receiptchef.infra.preferences_store import PreferencesStore
    from receiptchef.infra.sample_llm_client import SampleLLMClient
    from receiptchef.services.registry import make_services
    from receiptchef.ui.pages import generator, planner, settings
    from receiptchef.ui.session import SessionStore

    store = SessionStore()
    services = make_services(
        SampleLLMClient(load_sample_responses()), load_reference_recipes(), load_dietary_terms()
    )
    page = st.session_state.get("test_page", "generator")
    if page == "settings":
        settings.render(store, PreferencesStore(Path(os.environ["RECEIPTCHEF_PREFERENCES_PATH"])))
    elif page == "planner":
        planner.render(store, services)
    else:
        generator.render(store, services)


def start(dietary: DietaryPreferences = NO_DIET, page: str = "generator", **state: Any) -> AppTest:
    at = AppTest.from_function(_page, default_timeout=30)
    at.session_state["test_page"] = page
    at.session_state["rc_dietary"] = dietary
    at.session_state["rc_sample_mode"] = state.pop("sample", True)
    for key, value in state.items():
        at.session_state[key] = value
    at.run()
    assert not at.exception, at.exception
    return at


def click(at: AppTest, key: str) -> AppTest:
    at.button(key=key).click().run()
    assert not at.exception, at.exception
    return at


def texts(at: AppTest) -> str:
    parts: list[object] = []
    for group in (at.markdown, at.warning, at.info, at.error, at.success, at.caption, at.title):
        parts += [e.value for e in group]
    return "\n".join(str(p) for p in parts)


def to_plan(at: AppTest) -> AppTest:
    """Sample Journey A: sample receipt, review 3 lines, confirm, suggest recipes."""
    click(at, "sample_receipt_button")
    for key in [b.key for b in at.button if b.key and b.key.startswith("looks_right_")]:
        click(at, key)
    click(at, "confirm_list_button")
    return click(at, "suggest_recipes_button")


def test_scenario_2_generator_runs_on_recorded_data() -> None:
    at = start()
    assert "a saved Wegmans receipt with 13 items" in texts(at)
    assert not at.get("file_uploader")  # uploader replaced (BR-S8)
    assert len([b for b in at.button if (b.key or "").startswith("looks_right_")]) == 0
    click(at, "sample_receipt_button")
    assert len([b for b in at.button if (b.key or "").startswith("looks_right_")]) == 3
    at = to_plan(start())
    shown = texts(at)
    assert "Beef and bok choy stir-fry" in shown and "Egg fried rice" in shown
    assert "The sample plan has 2 Chinese dishes in about 30 minutes." in shown


def test_scenario_4_no_beef_not_shown() -> None:
    at = to_plan(start(NO_BEEF))
    shown = texts(at)
    assert "The sample plan does not fit your saved preferences, so it is not shown." in shown
    assert "Beef and bok choy stir-fry" not in shown


def test_scenario_5_disabled_actions_and_working_ones() -> None:
    at = to_plan(start())
    for key in (
        "fup_replace",
        "fup_different",
        "fup_count",
        "fup_adjust",
        "fup_explain",
        "fup_other",
    ):
        assert at.button(key=key).disabled
    assert at.button(key="fup_chat_send").disabled and at.text_area[0].disabled
    assert 'only "What else do I need to buy?"' in texts(at)
    click(at, "fup_additional")
    assert "Assumed pantry items (please check): soy sauce, cooking oil, rice" in texts(at)
    click(at, "make_shopping_list")
    at.session_state["test_page"] = "planner"
    at.run()
    assert not at.exception, at.exception
    assert at.text_area(key="planner_description_input").disabled
    assert at.button(key="planner_pref_submit").disabled
    assert at.button(key="planner_fup_replace").disabled
    assert "4. Shopping list" in [s.value for s in at.subheader]
    assert {b.key for b in at.button if (b.key or "").startswith("shop_have_")} == {
        "shop_have_soy_sauce", "shop_have_cooking_oil", "shop_have_rice",
    }  # fmt: skip


def test_scenario_6_settings_toggle_clears_work() -> None:
    at = start(page="settings", sample=False, rc_rows=["x"], rc_results=["y"])
    assert not at.toggle(key="settings_sample_mode").value
    at.toggle(key="settings_sample_mode").set_value(True).run()
    assert not at.exception, at.exception
    assert at.session_state["rc_sample_mode"] is True
    assert "rc_rows" not in at.session_state and "rc_results" not in at.session_state
    assert at.session_state["rc_dietary"] == NO_DIET
    at.session_state["rc_rows"] = ["sample row"]
    at.toggle(key="settings_sample_mode").set_value(False).run()
    assert at.session_state["rc_sample_mode"] is False
    assert "rc_rows" not in at.session_state


@pytest.fixture
def no_anthropic(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_a: object, **_k: object) -> None:
        raise AssertionError("the Anthropic client must not be built in sample mode")

    monkeypatch.setattr(anthropic, "Anthropic", refuse)
    monkeypatch.setattr(llm_client.AnthropicLLMClient, "__init__", refuse)


@pytest.mark.usefixtures("no_anthropic")
def test_scenarios_1_and_3_full_app_without_key() -> None:
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    assert "ReceiptChef needs an Anthropic API key" in texts(at)
    click(at, "try_sample_mode")
    assert "Sample - saved example data" in [i.value for i in at.info]
    click(at, "onboarding_none")
    assert "Generator" in [t.value for t in at.title]
    assert "Sample - saved example data" in [i.value for i in at.info]
    to_plan(at)
    assert "Beef and bok choy stir-fry" in texts(at)


@pytest.mark.usefixtures("no_anthropic")
def test_scenario_2_full_app_with_key_never_builds_client(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-not-real")
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["rc_sample_mode"] = True
    at.run()
    assert not at.exception, at.exception
    click(at, "onboarding_none")
    to_plan(at)
    assert "Egg fried rice" in texts(at)
