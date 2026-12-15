"""PlannerService (C-11; U5 BR-N1 to BR-N4, BR-O1 to BR-O3, BR-F2p, U5-D11).

Planner requests go through the U3 pipeline; the handoff and the shopping list make no call.
"""

from __future__ import annotations

from collections.abc import Collection

from receiptchef.domain.models import (
    MAX_LIST_ITEMS,
    ConfirmedIngredientList,
    DietaryPreferences,
    FrozenModel,
    MealPlan,
    RecipePreferences,
    ShoppingList,
)
from receiptchef.domain.requests import PlanRequest
from receiptchef.domain.results import PipelineResult
from receiptchef.domain.shopping import build_shopping_list, shopping_key
from receiptchef.services.recipe_pipeline import ProgressCallback, RecipePipeline


class PlannerState(FrozenModel):
    """What the Generator hands to the Planner (US-PLN-04)."""

    result: PipelineResult
    preferences: RecipePreferences
    confirmed: ConfirmedIngredientList | None = None


class PlannerService:
    def __init__(self, pipeline: RecipePipeline) -> None:
        self._pipeline = pipeline

    def propose(
        self,
        description: str,
        preferences: RecipePreferences,
        dietary: DietaryPreferences,
        on_progress: ProgressCallback | None = None,
    ) -> PipelineResult:
        """Dishes from a description, no clarifying question (BR-N2, FR-9.3)."""
        request = PlanRequest(
            source="planner",
            confirmed=None,
            description=description.strip(),
            preferences=preferences,
            dietary=dietary,
        )
        return self._pipeline.run(request, on_progress=on_progress)

    @staticmethod
    def from_generator(
        result: PipelineResult,
        preferences: RecipePreferences,
        confirmed: ConfirmedIngredientList | None,
    ) -> PlannerState:
        """Handoff without a model call (BR-O2)."""
        if result.plan is None:
            raise ValueError("only a result with a plan can be handed to the Planner")
        return PlannerState(result=result, preferences=preferences, confirmed=confirmed)

    @staticmethod
    def shopping_list(
        plan: MealPlan,
        confirmed: ConfirmedIngredientList | None,
        marks: Collection[str] = (),
        unmarked: Collection[str] = (),
    ) -> ShoppingList:
        return build_shopping_list(
            plan, confirmed.items if confirmed else None, marks=marks, unmarked=unmarked
        )

    @staticmethod
    def followup_confirmed(
        confirmed: ConfirmedIngredientList | None, have: list[str]
    ) -> ConfirmedIngredientList | None:
        """Planner's "already have" list for follow-ups: confirmed plus marked (BR-F2p, Q3 A)."""
        names: dict[str, str] = {}
        for name in [*(confirmed.items if confirmed else []), *have]:
            names.setdefault(shopping_key(name) or name.casefold(), name)
        items = list(names.values())[:MAX_LIST_ITEMS]
        return ConfirmedIngredientList(items=items) if items else None
