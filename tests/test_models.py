"""Domain model tests: TP-2 (round-trip), TP-4 and TP-6 (invariants), field limits."""

from __future__ import annotations

from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st
from pydantic import BaseModel, ValidationError

from receiptchef.domain.models import (
    ChatTurn,
    ConfirmedIngredientList,
    DietaryOption,
    DietaryPreferences,
    PreferencesFile,
    PreparedImage,
    PromptMessage,
    PromptParts,
    make_preferences,
)
from receiptchef.domain.results import LLMResponse, PreferencesLoadResult
from tests import strategies as s

ROUND_TRIP_STRATEGIES: dict[str, st.SearchStrategy[Any]] = {
    "dietary_preferences": s.dietary_preferences(),
    "preferences_file": s.dietary_preferences().map(lambda p: PreferencesFile(preferences=p)),
    "prompt_parts": s.prompt_parts(),
    "prepared_image": s.prepared_images(),
    "extracted_item": s.extracted_items(),
    "ingredient_row": s.ingredient_rows(),
    "confirmed_list": s.confirmed_lists(),
    "recipe_preferences": s.recipe_preferences(),
    "meal_plan": s.meal_plans(),
    "check_problem": s.check_problems(),
    "shopping_list": s.shopping_lists(),
    "follow_up_action": s.follow_up_actions(),
    "chat_turn": s.chat_turns(),
}


@pytest.mark.parametrize("name", sorted(ROUND_TRIP_STRATEGIES))
def test_model_json_round_trip(name: str) -> None:
    """TP-2: model_validate_json(model_dump_json()) == model for every shared model."""

    @given(ROUND_TRIP_STRATEGIES[name])
    def check(model: BaseModel) -> None:
        assert type(model).model_validate_json(model.model_dump_json()) == model

    check()


@given(s.llm_responses())
def test_llm_response_round_trip_and_consistency(response: LLMResponse[DietaryPreferences]) -> None:
    """TP-2 and TP-6 (BR-L4)."""
    parsed = LLMResponse[DietaryPreferences].model_validate_json(response.model_dump_json())
    assert parsed == response
    if response.status == "ok":
        assert response.value is not None and response.error_kind is None
    else:
        assert response.value is None and response.error_kind in s.ERROR_KINDS


@given(s.preferences_inputs())
def test_make_preferences_invariants(
    inputs: tuple[frozenset[DietaryOption], str | None, str],
) -> None:
    """TP-4: BR-P2 / BR-P3 / BR-P4 hold for any form input."""
    options, text, action = inputs
    prefs = make_preferences(options, text, action)  # type: ignore[arg-type]
    if prefs.onboarding_state != "saved":
        assert not prefs.options and prefs.other_text is None
    else:
        assert prefs.options or prefs.other_text
    if prefs.other_text is not None:
        assert prefs.other_text == prefs.other_text.strip()
        assert 1 <= len(prefs.other_text) <= 200
    expected_state = {"none": "none", "skip": "skipped"}.get(action)
    if expected_state:
        assert prefs.onboarding_state == expected_state


def test_save_with_nothing_selected_is_none() -> None:
    assert make_preferences(set(), "   ", "save").onboarding_state == "none"


def test_save_with_options_keeps_them() -> None:
    prefs = make_preferences({DietaryOption.PEANUTS, DietaryOption.HALAL}, " kosher ", "save")
    assert prefs.onboarding_state == "saved"
    assert prefs.options == {DietaryOption.PEANUTS, DietaryOption.HALAL}
    assert prefs.other_text == "kosher"


def test_other_text_over_200_rejected() -> None:
    with pytest.raises(ValidationError):
        DietaryPreferences(onboarding_state="saved", other_text="x" * 201)


def test_none_state_with_options_rejected() -> None:
    with pytest.raises(ValidationError):
        DietaryPreferences(onboarding_state="none", options=frozenset({DietaryOption.DAIRY}))


def test_models_are_frozen_and_forbid_extra() -> None:
    prefs = DietaryPreferences(onboarding_state="none")
    with pytest.raises(ValidationError):
        prefs.onboarding_state = "saved"  # type: ignore[misc]
    with pytest.raises(ValidationError):
        DietaryPreferences.model_validate({"onboarding_state": "none", "extra": 1})


def test_prompt_parts_must_start_and_end_with_user() -> None:
    with pytest.raises(ValidationError):
        PromptParts(system="s", messages=[PromptMessage(role="assistant", text="a")])
    with pytest.raises(ValidationError):
        PromptParts(system="s", messages=[])


def test_prepared_image_size_limit() -> None:
    with pytest.raises(ValidationError):
        PreparedImage(data=b"", media_type="image/jpeg")
    with pytest.raises(ValidationError):
        PreparedImage(data=b"x", media_type="image/gif")  # type: ignore[arg-type]


def test_chat_user_text_limit() -> None:
    ChatTurn(role="assistant", text="x" * 2000)
    with pytest.raises(ValidationError):
        ChatTurn(role="user", text="x" * 501)


def test_confirmed_list_limits() -> None:
    with pytest.raises(ValidationError):
        ConfirmedIngredientList(items=["egg"] * 61)
    with pytest.raises(ValidationError):
        ConfirmedIngredientList(items=["x" * 61])


def test_llm_response_rejects_inconsistent_states() -> None:
    with pytest.raises(ValidationError):
        LLMResponse[DietaryPreferences](status="ok")
    with pytest.raises(ValidationError):
        LLMResponse[DietaryPreferences](status="unavailable")


def test_preferences_load_result_consistency() -> None:
    with pytest.raises(ValidationError):
        PreferencesLoadResult(
            status="missing", preferences=DietaryPreferences(onboarding_state="none")
        )
    with pytest.raises(ValidationError):
        PreferencesLoadResult(status="ok")


def test_image_extraction_error_kind_is_optional() -> None:
    """[U2] U2-D2: additive field, default None, round-trips."""
    from receiptchef.domain.results import ImageExtraction

    plain = ImageExtraction(image_index=0, status="ok", items=[])
    failed = ImageExtraction(image_index=1, status="unavailable", items=[], error_kind="timeout")
    assert plain.error_kind is None
    assert ImageExtraction.model_validate_json(failed.model_dump_json()) == failed
