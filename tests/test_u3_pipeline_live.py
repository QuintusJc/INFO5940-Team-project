"""Live generation test (NR-U3-11): calls the real API; run manually with
`uv run pytest -m live -s tests/test_u3_pipeline_live.py`. Report only, no threshold.

Uses the shipped, team-reviewed data files. At most 6 model calls (2 requests x 3).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from dotenv import dotenv_values

from receiptchef.domain.models import (
    CalorieRange,
    ConfirmedIngredientList,
    Cuisine,
    DietaryOption,
    DietaryPreferences,
    RecipePreferences,
)
from receiptchef.domain.requests import PlanRequest
from receiptchef.infra.data_loader import load_dietary_terms, load_reference_recipes
from receiptchef.infra.llm_client import AnthropicLLMClient
from receiptchef.services.recipe_pipeline import RecipePipeline

PROJECT_ENV = Path(__file__).resolve().parents[1] / ".env"
JOURNEY_A_LIST = ["eggs", "tomatoes", "green onions", "rice", "bok choy", "garlic", "soy sauce"]
JOURNEY_B_LIST = ["chicken thighs", "peanuts", "bok choy", "rice", "garlic", "ginger", "eggs"]


@pytest.mark.live
def test_live_generation_report() -> None:
    env = dotenv_values(PROJECT_ENV)
    key = env.get("ANTHROPIC_API_KEY")
    if not key or key == "your_api_key_here":
        pytest.skip("ANTHROPIC_API_KEY is not set in .env")
    model = env.get("RECEIPTCHEF_MODEL") or "claude-sonnet-5-5"
    effort = env.get("RECEIPTCHEF_EFFORT") or "low"
    llm = AnthropicLLMClient(api_key=key, model=model, effort=effort)  # type: ignore[arg-type]
    pipeline = RecipePipeline(llm, load_reference_recipes(), load_dietary_terms())

    requests = {
        "Journey A step 6": PlanRequest(
            source="generator",
            confirmed=ConfirmedIngredientList(items=JOURNEY_A_LIST),
            preferences=RecipePreferences(
                dish_count=2,
                max_total_minutes=30,
                calorie_range=CalorieRange.NO_PREFERENCE,
                cuisine=Cuisine.CHINESE,
            ),
            dietary=DietaryPreferences(onboarding_state="none"),
        ),
        "Journey B (peanuts, halal, 3 dishes in 15 min)": PlanRequest(
            source="generator",
            confirmed=ConfirmedIngredientList(items=JOURNEY_B_LIST),
            preferences=RecipePreferences(
                dish_count=3,
                max_total_minutes=15,
                calorie_range=CalorieRange.FROM_400_TO_600,
                cuisine=Cuisine.CHINESE,
            ),
            dietary=DietaryPreferences(
                options=frozenset({DietaryOption.PEANUTS, DietaryOption.HALAL}),
                onboarding_state="saved",
            ),
        ),
    }
    print(f"\nLive generation report (model {model}, effort {effort})")
    for label, request in requests.items():
        result = pipeline.run(request)
        print(f"{label}: status={result.status} calls={result.generation_calls}")
        print(f"  problems on last attempt: {[p.detail for p in result.problems_last_attempt]}")
        if result.error_kind:
            print(f"  error_kind={result.error_kind}")
        if result.plan is not None:
            p = result.plan
            print(
                f"  plan: {[d.name for d in p.dishes]} minutes={p.total_minutes} "
                f"kcal={[d.kcal for d in p.dishes]} total={p.total_kcal} "
                f"plan_b={p.is_plan_b} label={p.purchase_label} changes={p.changes_from_request}"
            )
            if result.conflict_explanation:
                print(f"  explanation: {result.conflict_explanation}")
        assert result.generation_calls <= 3
        if result.plan is not None:
            assert not any(x.kind == "dietary" for x in result.problems_last_attempt)
