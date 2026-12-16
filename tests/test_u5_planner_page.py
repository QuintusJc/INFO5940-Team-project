"""Planner page and the Generator handoff with AppTest and FakeLLMClient (integration
checkpoint 5): Journey D, Journey C steps 3-4, the list follows a follow-up (US-FUP-09 Sc. 2),
unavailable + Try again, icons (Could), Generator follow-up handoff (US-FUP-07 Sc. 2)."""

from __future__ import annotations

from typing import Any

from streamlit.testing.v1 import AppTest

from receiptchef.domain.models import ConfirmedIngredientList, DietaryPreferences
from receiptchef.domain.results import LLMResponse, PipelineResult
from receiptchef.services.prompts import GenerationSchema
from tests.fakes.fake_llm_client import FakeLLMClient, Recorded
from tests.u4_data import CONFIRMED_A, PLAN_A, PREFS_A
from tests.u4_data import PLAN_A_MILK as PLAN_A_MILK_SCHEMA
from tests.u5_data import PLAN_D2, PLAN_D3, PLAN_D_MEAT, VEGETARIAN


def _page(fake: object, icons: bool) -> None:
    import streamlit as st

    from receiptchef.infra.data_loader import load_icon_catalog
    from receiptchef.services.registry import make_services
    from receiptchef.ui.pages import generator, planner
    from receiptchef.ui.session import SessionStore
    from tests.u3_data import REFERENCE, TERMS

    services = make_services(fake, REFERENCE, TERMS, load_icon_catalog() if icons else None)
    page = generator if st.session_state.get("test_page") == "generator" else planner
    page.render(SessionStore(), services)


def start(
    responses: list[Recorded],
    dietary: DietaryPreferences | None = None,
    page: str = "planner",
    icons: bool = False,
    **state: Any,
) -> tuple[AppTest, FakeLLMClient]:
    fake = FakeLLMClient(responses)
    at = AppTest.from_function(_page, args=(fake, icons), default_timeout=30)
    at.session_state["test_page"] = page
    at.session_state["rc_dietary"] = dietary
    for key, value in state.items():
        at.session_state[key] = value
    at.run()
    assert not at.exception, at.exception
    return at, fake


def click(at: AppTest, key: str) -> AppTest:
    at.button(key=key).click().run()
    assert not at.exception, at.exception
    return at


def html_text(at: AppTest) -> str:
    return "\n".join(str(getattr(e, "proto", e)) for e in at.get("html"))


def to_buy(at: AppTest) -> list[str]:
    return [b.key.removeprefix("shop_have_") for b in at.button if b.key.startswith("shop_have_")]


def have(at: AppTest) -> list[str]:
    return [b.key.removeprefix("shop_undo_") for b in at.button if b.key.startswith("shop_undo_")]


def describe(at: AppTest, text: str) -> AppTest:
    at.text_area(key="planner_description_input").set_value(text).run()
    return at


def test_journey_d_from_scratch() -> None:
    at, fake = start([PLAN_D_MEAT, PLAN_D3, PLAN_D2], VEGETARIAN)
    assert at.button(key="planner_pref_submit").disabled  # BR-N1
    describe(at, "a Mexican dinner, nothing too spicy")
    assert not at.button(key="planner_pref_submit").disabled
    at.radio(key="planner_pref_dishes").set_value(3)
    at.radio(key="planner_pref_minutes").set_value(45)
    click(at, "planner_pref_submit")
    # Step 1-2: the chicken plan is revised by the pipeline checks (vegetarian saved).
    assert fake.calls == ["text:GenerationSchema"] * 2
    assert "Chicken tacos" not in str([m.value for m in at.markdown])
    assert "Black bean tacos" in str([m.value for m in at.markdown])
    assert "4. Shopping list" not in [s.value for s in at.subheader]  # not accepted yet
    # Step 3: change to 2 dishes through the follow-up panel (fewer dishes: no call).
    click(at, "planner_fup_count")
    at.radio(key="planner_fup_new_count").set_value(2).run()
    at.multiselect(key="planner_fup_drop").set_value([2])
    click(at, "planner_fup_send")
    assert len(fake.calls) == 2
    # Steps 4-5: accept, combined list, mark rice and onion.
    click(at, "planner_accept")
    assert "4. Shopping list" in [s.value for s in at.subheader]
    assert to_buy(at) == ["black_bean", "onion", "garlic", "tortilla", "rice"]
    text = html_text(at)
    assert "garlic: 3 cloves - about 1 head (approximate)" in text
    assert "onion: 1" in text
    click(at, "shop_have_rice")
    click(at, "shop_have_onion")
    assert have(at) == ["onion", "rice"]
    assert "Store units are approximate." in [c.value for c in at.caption]
    click(at, "shop_undo_onion")
    assert have(at) == ["rice"]


def test_journey_c_handoff_then_list() -> None:
    confirmed = ConfirmedIngredientList(items=["eggs", "tomatoes", "bok choy", "garlic"])
    at, fake = start(
        [],
        page="generator",
        rc_confirmed_list=confirmed,
        rc_recipe_preferences=PREFS_A,
        rc_results=[
            PipelineResult(status="insufficient_ingredients", plan=PLAN_A, generation_calls=1)
        ],
    )
    click(at, "make_shopping_list")
    assert "Your shopping list is ready on the Planner page." in [s.value for s in at.success]
    at.session_state["test_page"] = "planner"
    at.run()
    assert not at.exception, at.exception
    assert fake.calls == []  # handoff without a model call (US-PLN-04 Scenario 1)
    assert "These dishes come from your Generator plan." in [i.value for i in at.info]
    # US-PLN-04 Scenario 2: confirmed items auto-marked; to buy = additional + pantry not confirmed.
    assert have(at) == ["egg", "tomato", "bok_choy", "garlic"]
    assert to_buy(at) == ["cream", "oil"]
    assert "From your confirmed ingredient list" in html_text(at)
    click(at, "shop_undo_garlic")  # US-PLN-03 Scenario 2
    assert "garlic" in to_buy(at)


def test_list_follows_followup() -> None:
    at, fake = start(
        [PLAN_A_MILK_SCHEMA],
        page="planner",
        rc_planner_results=[PipelineResult(status="ok", plan=PLAN_A, generation_calls=1)],
        rc_planner_recipe_preferences=PREFS_A,
        rc_planner_confirmed=CONFIRMED_A,
        rc_planner_accepted=True,
    )
    assert "cream" in have(at)
    click(at, "planner_fup_replace")
    at.selectbox(key="planner_fup_ingredient").set_value("cream")
    at.text_input(key="planner_fup_replacement").set_value("milk")
    click(at, "planner_fup_send")
    assert len(fake.calls) == 1
    assert "milk" in have(at) and "cream" not in have(at) + to_buy(at)  # US-FUP-09 Sc. 2


def test_unavailable_then_try_again() -> None:
    at, fake = start([LLMResponse[GenerationSchema].unavailable("network"), PLAN_D2])
    describe(at, "tacos")
    at.radio(key="planner_pref_minutes").set_value(45)
    click(at, "planner_pref_submit")
    assert at.button(key="planner_retry")
    click(at, "planner_retry")
    assert len(fake.calls) == 2 and at.button(key="planner_accept")


def test_icons_on_shopping_lines() -> None:
    at, _ = start(
        [],
        icons=True,
        rc_planner_results=[PipelineResult(status="ok", plan=PLAN_A, generation_calls=1)],
        rc_planner_recipe_preferences=PREFS_A,
        rc_planner_accepted=True,
    )
    assert html_text(at).count("data:image/webp;base64") >= 5  # one per line (Q2 A)


def test_generator_additional_list_handoff() -> None:
    at, _ = start(
        [],
        page="generator",
        rc_confirmed_list=CONFIRMED_A,
        rc_recipe_preferences=PREFS_A,
        rc_results=[PipelineResult(status="ok", plan=PLAN_A, generation_calls=1)],
    )
    click(at, "fup_additional")
    click(at, "make_shopping_list_extra")
    assert at.session_state["rc_planner_accepted"] is True
    assert at.session_state["rc_planner_results"][-1].plan == PLAN_A
