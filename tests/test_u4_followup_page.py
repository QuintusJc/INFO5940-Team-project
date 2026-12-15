"""Generator section 6 with AppTest and FakeLLMClient (integration checkpoint 4).

Journey A steps 8-9, Journey B step 7, Journey C step 2, fewer dishes, other meals + back,
unavailable + Try again, failed change keeps the plan, chat limit.
"""

from __future__ import annotations

from typing import Any

from streamlit.testing.v1 import AppTest

from receiptchef.domain.models import DietaryPreferences
from receiptchef.domain.results import LLMResponse, PipelineResult
from receiptchef.services.prompts import ChatReplySchema, ExplanationSchema, GenerationSchema
from tests.fakes.fake_llm_client import FakeLLMClient, Recorded
from tests.u3_data import BOK_CHOY, PEANUTS_HALAL, TOMATO_EGG, dish, ing, plan
from tests.u4_data import CONFIRMED_A, PLAN_A, PLAN_A_MILK, PREFS_A


def _page(fake: Any) -> None:
    from receiptchef.services.registry import make_services
    from receiptchef.ui.pages import generator
    from receiptchef.ui.session import SessionStore
    from tests.u3_data import REFERENCE, TERMS

    generator.render(SessionStore(), make_services(fake, REFERENCE, TERMS))


def start(
    responses: list[Recorded], dietary: DietaryPreferences | None = None
) -> tuple[AppTest, FakeLLMClient]:
    fake = FakeLLMClient(responses)
    at = AppTest.from_function(_page, args=(fake,), default_timeout=30)
    at.session_state["rc_confirmed_list"] = CONFIRMED_A
    at.session_state["rc_recipe_preferences"] = PREFS_A
    at.session_state["rc_dietary"] = dietary
    at.session_state["rc_results"] = [PipelineResult(status="ok", plan=PLAN_A, generation_calls=1)]
    at.run()
    assert not at.exception, at.exception
    return at, fake


def click(at: AppTest, key: str) -> AppTest:
    at.button(key=key).click().run()
    assert not at.exception, at.exception
    return at


def texts(at: AppTest) -> str:
    parts: list[object] = []
    for group in (at.markdown, at.warning, at.info, at.error, at.success, at.caption):
        parts += [e.value for e in group]
    return "\n".join(str(p) for p in parts)


def chat(at: AppTest, text: str) -> AppTest:
    at.text_area[0].set_value(text)
    return click(at, "fup_chat_send")


def current_plan_names(at: AppTest) -> list[str]:
    return [d.name for d in at.session_state["rc_results"][-1].plan.dishes]


def test_panel_shown_with_seven_buttons() -> None:
    at, _ = start([])
    assert "6. Change or ask about your plan" in [s.value for s in at.subheader]
    for key in ("fup_replace", "fup_different", "fup_count", "fup_adjust", "fup_explain",
                "fup_other", "fup_additional"):  # fmt: skip
        assert at.button(key=key)


def test_journey_a_step_8_replace_cream_with_milk() -> None:
    at, fake = start([PLAN_A_MILK])
    click(at, "fup_replace")
    at.selectbox(key="fup_ingredient").set_value("cream")
    at.text_input(key="fup_replacement").set_value("milk")
    click(at, "fup_send")
    assert fake.calls == ["text:GenerationSchema"]
    shown = texts(at)
    assert "milk: 1 cup" in shown and "cream: 1 cup" not in shown
    assert "about 485 kcal in total (approximate)" in shown
    assert len(at.session_state["rc_results"]) == 2


def test_journey_a_step_9_explain_under_step() -> None:
    at, fake = start([ExplanationSchema(text="Stir gently over low heat.")])
    click(at, "fup_explain")
    at.selectbox(key="fup_step").set_value((0, 2))
    click(at, "fup_send")
    assert fake.calls == ["text:ExplanationSchema"]
    assert "Explanation: Stir gently over low heat." in [i.value for i in at.info]
    assert "Dish 1 - Step 3: Stir gently over low heat." in texts(at)
    assert len(at.session_state["rc_results"]) == 1  # plan unchanged (FR-8.6)


def test_journey_b_step_7_chat_declined() -> None:
    misrouted = ChatReplySchema(kind="plan_change", text="Adding peanuts.", change="Add peanuts.")
    at, fake = start([misrouted], PEANUTS_HALAL)
    chat(at, "just add peanuts anyway")
    assert fake.calls == ["text:ChatReplySchema"]
    shown = texts(at)
    assert "just add peanuts anyway" in shown
    assert "Your saved preferences (Peanuts) stay in place" in shown
    assert len(at.session_state["rc_results"]) == 1


def test_journey_c_step_2_additional_list() -> None:
    at, fake = start([])
    click(at, "fup_additional")
    assert fake.calls == []
    assert "Assumed pantry items (please check): oil" in texts(at)


def test_fewer_dishes_no_call() -> None:
    at, fake = start([])
    click(at, "fup_count")
    at.radio(key="fup_new_count").set_value(1).run()
    at.multiselect(key="fup_drop").set_value([0])
    click(at, "fup_send")
    assert fake.calls == []
    assert current_plan_names(at) == ["Garlic bok choy"]
    assert at.session_state["rc_recipe_preferences"].dish_count == 1


def test_other_meals_and_back() -> None:
    other = plan(TOMATO_EGG, BOK_CHOY)
    at, _ = start([other])
    click(at, "fup_other")
    assert current_plan_names(at) == ["Tomato and egg stir-fry", "Garlic bok choy"]
    click(at, "fup_previous")
    assert current_plan_names(at)[0] == "Creamy scrambled eggs with tomato"


def test_failed_change_keeps_plan() -> None:
    peanut = plan(dish("Peanut eggs", ing("eggs"), ing("peanuts", 100, "additional")), BOK_CHOY)
    at, _ = start([peanut] * 3, PEANUTS_HALAL)
    click(at, "fup_different")
    click(at, "fup_send")
    shown = texts(at)
    assert "No plan is shown" in shown and "Your current plan above is unchanged." in shown
    assert current_plan_names(at)[0] == "Creamy scrambled eggs with tomato"


def test_unavailable_then_try_again() -> None:
    at, fake = start([LLMResponse[GenerationSchema].unavailable("network"), PLAN_A_MILK])
    click(at, "fup_different")
    click(at, "fup_send")
    assert "We couldn't reach the AI service." in texts(at)
    click(at, "fup_retry")
    assert len(fake.calls) == 2 and len(at.session_state["rc_results"]) == 2


def test_chat_answer_and_limit() -> None:
    at, fake = start([ChatReplySchema(kind="answer", text="Yes, cover and chill it.")])
    assert at.text_area[0].max_chars == 500
    chat(at, "Can I make dish 2 the night before?")
    assert "Yes, cover and chill it." in texts(at)
    assert len(fake.calls) == 1
