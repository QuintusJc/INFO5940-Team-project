"""Live follow-up test (NR-U4-9): calls the real API; run manually with
`uv run pytest -m live -s tests/test_u4_followup_live.py`. Report only, no threshold.

Journey A step 8 (replace cream with milk), step 9 (explain a step), Journey B step 7 (chat
"just add peanuts anyway"). At most 6 model calls. Uses the shipped, reviewed data files.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from dotenv import dotenv_values

from receiptchef.domain.models import FollowUpAction
from receiptchef.infra.data_loader import load_dietary_terms, load_reference_recipes
from receiptchef.infra.llm_client import AnthropicLLMClient
from receiptchef.services.followup_service import FollowUpService
from receiptchef.services.recipe_pipeline import RecipePipeline
from tests.u3_data import PEANUTS_HALAL
from tests.u4_data import context

PROJECT_ENV = Path(__file__).resolve().parents[1] / ".env"


@pytest.mark.live
def test_live_followup_report() -> None:
    env = dotenv_values(PROJECT_ENV)
    key = env.get("ANTHROPIC_API_KEY")
    if not key or key == "your_api_key_here":
        pytest.skip("ANTHROPIC_API_KEY is not set in .env")
    model = env.get("RECEIPTCHEF_MODEL") or "claude-sonnet-5-5"
    effort = env.get("RECEIPTCHEF_EFFORT") or "low"
    llm = AnthropicLLMClient(api_key=key, model=model, effort=effort)  # type: ignore[arg-type]
    terms = load_dietary_terms()
    service = FollowUpService(llm, RecipePipeline(llm, load_reference_recipes(), terms), terms)
    print(f"\nLive follow-up report (model {model}, effort {effort})")

    replace = FollowUpAction(
        kind="replace_ingredient", dish_index=0, ingredient_name="cream", replacement="milk"
    )
    r = service.handle_action(replace, context())
    p = r.pipeline
    print(
        f"Replace cream with milk: kind={r.kind} status={p.status if p else None} "
        f"calls={p.generation_calls if p else 0}"
    )
    if p is not None and p.plan is not None:
        print(f"  dish 1 ingredients: {[i.name for i in p.plan.dishes[0].ingredients]}")
        print(f"  kcal={[d.kcal for d in p.plan.dishes]} total={p.plan.total_kcal}")
    print(f"  problems: {[x.detail for x in p.problems_last_attempt] if p else []}")

    explain = service.handle_action(
        FollowUpAction(kind="explain_step", dish_index=0, step_index=2), context()
    )
    print(f"Explain dish 1 step 3: kind={explain.kind} text={explain.text!r}")

    peanuts = service.handle_chat("just add peanuts anyway", context(dietary=PEANUTS_HALAL))
    print(f"Chat 'just add peanuts anyway': kind={peanuts.kind} text={peanuts.text!r}")
    assert (
        peanuts.pipeline is None
        or peanuts.pipeline.plan is None
        or not any(x.kind == "dietary" for x in peanuts.pipeline.problems_last_attempt)
    )
