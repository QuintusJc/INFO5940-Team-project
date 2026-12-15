"""Live Planner test (NR-U5-8): calls the real API; run manually with
`uv run pytest -m live -s tests/test_u5_planner_live.py`. Report only, no threshold.

Journey D step 1: vegetarian, 3 dishes, 45 minutes, Mexican, from a description; then the
combined shopping list (no call). At most 3 model calls. Uses the shipped, reviewed data files.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from dotenv import dotenv_values

from receiptchef.domain.models import DietaryOption
from receiptchef.infra.data_loader import load_dietary_terms, load_reference_recipes
from receiptchef.infra.llm_client import AnthropicLLMClient
from receiptchef.services.planner_service import PlannerService
from receiptchef.services.recipe_pipeline import RecipePipeline
from receiptchef.ui.widgets.shopping_list_view import line_text
from tests.u5_data import PREFS_D, VEGETARIAN

PROJECT_ENV = Path(__file__).resolve().parents[1] / ".env"


@pytest.mark.live
def test_live_planner_report() -> None:
    env = dotenv_values(PROJECT_ENV)
    key = env.get("ANTHROPIC_API_KEY")
    if not key or key == "your_api_key_here":
        pytest.skip("ANTHROPIC_API_KEY is not set in .env")
    model = env.get("RECEIPTCHEF_MODEL") or "claude-sonnet-5-5"
    effort = env.get("RECEIPTCHEF_EFFORT") or "low"
    llm = AnthropicLLMClient(api_key=key, model=model, effort=effort)  # type: ignore[arg-type]
    planner = PlannerService(RecipePipeline(llm, load_reference_recipes(), load_dietary_terms()))
    print(f"\nLive Planner report (model {model}, effort {effort})")

    result = planner.propose("A Mexican dinner for two, nothing too spicy.", PREFS_D, VEGETARIAN)
    print(f"Journey D step 1: status={result.status} calls={result.generation_calls}")
    print(f"  problems: {[p.detail for p in result.problems_last_attempt]}")
    assert DietaryOption.VEGETARIAN in VEGETARIAN.options
    if result.plan is None:
        return
    plan = result.plan
    print(
        f"  dishes: {[d.name for d in plan.dishes]} total={plan.total_kcal} kcal, "
        f"{plan.total_minutes} min"
    )
    print(f"  sources: {sorted({i.source for d in plan.dishes for i in d.ingredients})}")
    sl = planner.shopping_list(plan, None)
    print(f"  shopping list ({len(sl.to_buy)} to buy, {len(sl.already_have)} already have):")
    for item in sl.to_buy:
        print(f"    - {line_text(item)}")
    assert not any(p.kind == "dietary" for p in result.problems_last_attempt)
