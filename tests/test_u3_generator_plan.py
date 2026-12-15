"""Generator sections 4-5 with AppTest and FakeLLMClient (integration checkpoint 3).

Journey A steps 6-7, Journey B steps 4-6 and 8, Journey C step 1, no safe plan, unavailable +
Try again, regenerate offer (US-ONB-03 Scenario 3), icons (Could), free-text note.
"""

from __future__ import annotations

from typing import Any

from streamlit.testing.v1 import AppTest

from receiptchef.domain.models import ConfirmedIngredientList, DietaryPreferences
from receiptchef.domain.results import LLMResponse
from receiptchef.services.prompts import GenerationSchema
from tests.fakes.fake_llm_client import FakeLLMClient, Recorded
from tests.u3_data import (
    BOK_CHOY,
    CONFIRMED,
    JOURNEY_A,
    PEANUTS_HALAL,
    TOMATO_EGG,
    dish,
    ing,
    plan,
)


def _page(fake: Any, with_icons: bool) -> None:
    from receiptchef.infra.data_loader import load_icon_catalog
    from receiptchef.services.registry import make_services
    from receiptchef.ui.pages import generator
    from receiptchef.ui.session import SessionStore
    from tests.u3_data import REFERENCE, TERMS

    icons = load_icon_catalog() if with_icons else None
    generator.render(SessionStore(), make_services(fake, REFERENCE, TERMS, icons))


def start(
    responses: list[Recorded],
    dietary: DietaryPreferences | None = None,
    confirmed: ConfirmedIngredientList = CONFIRMED,
    with_icons: bool = False,
) -> tuple[AppTest, FakeLLMClient]:
    fake = FakeLLMClient(responses)
    at = AppTest.from_function(_page, args=(fake, with_icons), default_timeout=30)
    at.session_state["rc_confirmed_list"] = confirmed
    at.session_state["rc_dietary"] = dietary
    at.run()
    assert not at.exception, at.exception
    return at, fake


def suggest(at: AppTest, **choices: object) -> AppTest:
    for key, value in choices.items():
        at.radio(key=key).set_value(value)
    at.button(key="suggest_recipes_button").click().run()
    assert not at.exception, at.exception
    return at


def texts(at: AppTest) -> str:
    parts: list[object] = []
    for group in (at.markdown, at.warning, at.info, at.error, at.success, at.caption):
        parts += [e.value for e in group]
    return "\n".join(str(p) for p in parts)


def test_form_shown_only_with_confirmed_list() -> None:
    fake = FakeLLMClient([])
    at = AppTest.from_function(_page, args=(fake, False), default_timeout=30).run()
    assert not at.exception
    assert "4. Recipe preferences" not in [s.value for s in at.subheader]


def test_journey_a_steps_6_7() -> None:
    at, fake = start([JOURNEY_A])
    shown = texts(at)
    assert "Time is for cooking the whole set of dishes." in shown
    assert "Calories are per dish, for all the quantities in the recipe, not per person." in shown
    assert at.radio(key="pref_dishes").value == 2
    suggest(at)
    shown = texts(at)
    assert len(fake.calls) == 1
    assert "### Your plan" in shown
    assert "About 25 minutes in total (approximate)" in shown
    assert "about 515 kcal in total (approximate)" in shown
    assert "Chinese · about 390 kcal (approximate)" in shown
    assert "**From your list**" in shown and "Assumed pantry items (please check)" in shown
    assert "You'll also need" not in shown
    assert "Uses your confirmed ingredients" in shown
    assert "cannot guarantee that recipes are free of allergens" in shown
    assert "Calories are approximate estimates." in shown
    assert at.session_state["rc_recipe_preferences"].dish_count == 2


def test_journey_b_plan_b_keeps_peanuts() -> None:
    confirmed = ConfirmedIngredientList(items=[*CONFIRMED.items, "peanuts"])
    satay = dish("Satay chicken", ing("peanut sauce", 200, "additional"))
    two = plan(TOMATO_EGG, BOK_CHOY)
    at, fake = start([plan(TOMATO_EGG, BOK_CHOY, satay), two, two], PEANUTS_HALAL, confirmed)
    suggest(at, pref_dishes=3)
    shown = texts(at)
    assert len(fake.calls) == 3
    assert "### Plan B" in shown
    assert "2 dishes instead of 3" in shown
    assert "Your dietary preferences (Peanuts, Halal) were kept." in shown
    assert "You can use this Plan B, change your preferences above" in shown
    assert "Use halal-certified meat." in shown
    assert "Satay" not in shown and "peanut sauce" not in shown
    assert "cannot guarantee that recipes are free of allergens" in shown  # step 8


def test_journey_c_insufficient() -> None:
    short = plan(
        dish(
            "Egg rice",
            ing("eggs"),
            ing("rice", 200, "additional"),
            ing("spinach", 30, "additional"),
        ),
        dish("Garlic greens", ing("garlic"), ing("bok choy")),
        outcome="insufficient_ingredients",
    )
    at, _ = start([short])
    suggest(at)
    shown = texts(at)
    assert (
        "Your list doesn't have enough for a full meal. You'll also need: rice, spinach." in shown
    )
    assert "Requires additional purchases" in shown and "You'll also need" in shown


def test_no_safe_plan() -> None:
    peanut = plan(dish("Peanut noodles", ing("peanuts", 300, "additional")), BOK_CHOY)
    at, _ = start([peanut] * 3, PEANUTS_HALAL)
    suggest(at)
    shown = texts(at)
    assert "keeps your dietary preferences (Peanuts, Halal). No plan is shown." in shown
    assert "Peanut noodles" not in shown and "### Your plan" not in shown


def test_no_safe_plan_without_dietary_problem() -> None:
    wrong = plan(dish("Mystery", ing("saffron", 50)), BOK_CHOY)  # saffron is not confirmed
    at, _ = start([wrong] * 3)
    suggest(at)
    assert "couldn't create a plan that passes our checks" in texts(at)


def test_unavailable_then_try_again() -> None:
    at, fake = start([LLMResponse[GenerationSchema].unavailable("network"), JOURNEY_A])
    suggest(at)
    assert "We couldn't reach the AI service." in texts(at)
    at.button(key="plan_retry").click().run()
    assert not at.exception
    assert "### Your plan" in texts(at) and len(fake.calls) == 2


def test_regenerate_offer() -> None:
    at, fake = start([JOURNEY_A, JOURNEY_A])
    suggest(at)
    at.session_state["rc_preferences_changed"] = True
    at.run()
    assert "Your current plan was made with your previous preferences." in texts(at)
    at.button(key="regenerate_button").click().run()
    assert not at.exception
    assert len(fake.calls) == 2
    assert not at.session_state["rc_preferences_changed"]
    assert "previous preferences" not in texts(at)


def test_icons_and_free_text_note() -> None:
    dietary = DietaryPreferences(other_text="no cilantro", onboarding_state="saved")
    at, _ = start([JOURNEY_A], dietary, with_icons=True)
    assert "Other restrictions you typed are checked by AI only." in texts(at)
    suggest(at)
    html = "".join(str(e.proto.body) for e in at.get("html"))
    assert html.count("<img") == 7 and "eggs: 1 cup" in html
