"""(Could) Sample mode data and client (C-28): TP-S-1 to TP-S-3, loaders, clearing the work."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from receiptchef.domain.dietary import find_conflicts
from receiptchef.domain.models import ConfirmedIngredientList, DietaryOption, DietaryPreferences
from receiptchef.domain.requests import PlanRequest
from receiptchef.infra.data_loader import (
    DataFileError,
    load_dietary_terms,
    load_reference_recipes,
    load_sample_responses,
    placeholder_image,
)
from receiptchef.infra.sample_llm_client import SampleLLMClient, SampleResponses
from receiptchef.services.extraction_service import ReceiptExtractionService
from receiptchef.services.prompts import (
    ChatReplySchema,
    ExplanationSchema,
    GenerationSchema,
    ReceiptExtractionSchema,
)
from receiptchef.services.recipe_pipeline import RecipePipeline
from receiptchef.ui.session_reset import clear_work
from receiptchef.ui.widgets.preference_form import DEFAULT
from tests.strategies import dietary_preferences

RECORDED = load_sample_responses()
TERMS = load_dietary_terms()
REFERENCE = load_reference_recipes()


def sample_confirmed() -> ConfirmedIngredientList:
    client = SampleLLMClient(RECORDED)
    result = ReceiptExtractionService(client).extract([placeholder_image()])
    return ConfirmedIngredientList(items=[r.name for r in result.rows])


def run_plan(dietary: DietaryPreferences) -> tuple[Any, SampleLLMClient]:
    client = SampleLLMClient(RECORDED)
    request = PlanRequest(
        source="generator", confirmed=sample_confirmed(), preferences=DEFAULT, dietary=dietary
    )
    return RecipePipeline(client, REFERENCE, TERMS).run(request), client


def test_tp_s_1_recordings_validate() -> None:
    """NFR-5.11: every recording validates into the schema it is keyed by."""
    schemas = {
        "ReceiptExtractionSchema": ReceiptExtractionSchema,
        "GenerationSchema": GenerationSchema,
    }
    assert set(RECORDED.responses) == set(schemas)
    for name, schema in schemas.items():
        schema.model_validate(RECORDED.responses[name])
    receipt = ReceiptExtractionSchema.model_validate(RECORDED.responses["ReceiptExtractionSchema"])
    assert len(receipt.items) == 13
    assert sum(i.status == "unclear" for i in receipt.items) == 3


def test_tp_s_1_plan_passes_checks_without_restrictions() -> None:
    result, client = run_plan(DietaryPreferences(onboarding_state="none"))
    assert result.status == "ok" and client.calls == 1
    assert result.plan is not None
    assert [d.name for d in result.plan.dishes] == ["Beef and bok choy stir-fry", "Egg fried rice"]
    assert result.plan.total_kcal == sum(d.kcal or 0 for d in result.plan.dishes)


def test_scenario_4_no_beef_withheld() -> None:
    no_beef = DietaryPreferences(
        options=frozenset({DietaryOption.NO_BEEF}), onboarding_state="saved"
    )
    result, client = run_plan(no_beef)
    assert result.status == "no_safe_plan" and client.calls == 3  # bounded (S-D2)


def test_unrecorded_and_broken() -> None:
    client = SampleLLMClient(RECORDED)
    for schema in (ChatReplySchema, ExplanationSchema):
        response = client.text_json(None, schema)  # type: ignore[arg-type]
        assert response.status == "unavailable" and response.error_kind == "sample_mode"
    broken = SampleLLMClient(
        SampleResponses(format_version=1, description="x", responses={"ExplanationSchema": {}})
    )
    assert broken.text_json(None, ExplanationSchema).status == "invalid_output"  # type: ignore[arg-type]
    assert client.calls == 0


@given(
    st.sampled_from([ReceiptExtractionSchema, GenerationSchema, ChatReplySchema, ExplanationSchema])
)
def test_tp_s_2_answer_or_unavailable(schema: type[Any]) -> None:
    response = SampleLLMClient(RECORDED).text_json(None, schema)  # type: ignore[arg-type]
    if schema.__name__ in RECORDED.responses:
        assert response.status == "ok" and isinstance(response.value, schema)
    else:
        assert response.status == "unavailable" and response.error_kind == "sample_mode"


@settings(max_examples=40, deadline=None)
@given(dietary_preferences())
def test_tp_s_3_shown_plan_is_safe(dietary: DietaryPreferences) -> None:
    result, client = run_plan(dietary)
    assert client.calls <= 3
    if result.plan is not None and result.status in {"ok", "plan_b"}:
        assert find_conflicts(result.plan, dietary, TERMS) == []


def test_loader_errors(tmp_path: Path) -> None:
    with pytest.raises(DataFileError):
        load_sample_responses(tmp_path / "missing.json")
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"format_version": 2, "description": "", "responses": {}}))
    with pytest.raises(DataFileError):
        load_sample_responses(bad)
    with pytest.raises(DataFileError):
        placeholder_image(tmp_path / "missing.webp")


def test_clear_work_keeps_preferences_and_flag() -> None:
    state: dict[str, Any] = {
        "rc_dietary": "kept",
        "rc_sample_mode": True,
        "rc_ui_pages": {},
        "rc_rows": [1],
        "rc_results": [1],
        "rc_planner_marks": {"rice"},
        "rc_ui_upload_version": 2,
        "rc_ui_fup_chat_version": 0,
        "planner_description_input": "tacos",
        "other_widget": 1,
    }
    clear_work(state)
    assert state == {
        "rc_dietary": "kept",
        "rc_sample_mode": True,
        "rc_ui_pages": {},
        "rc_ui_upload_version": 3,
        "rc_ui_fup_chat_version": 1,
        "other_widget": 1,
    }
