"""Plan request (C-09 contract, U3-D17): lives in domain so checks can read it."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from receiptchef.domain.models import (
    MAX_USER_TEXT_CHARS,
    ConfirmedIngredientList,
    DietaryPreferences,
    FrozenModel,
    MealPlan,
    RecipePreferences,
)


class PlanRequest(FrozenModel):
    source: Literal["generator", "planner", "followup"]
    confirmed: ConfirmedIngredientList | None = None  # None for a Planner request from scratch
    description: str | None = Field(default=None, max_length=MAX_USER_TEXT_CHARS)
    preferences: RecipePreferences
    dietary: DietaryPreferences
    current_plan: MealPlan | None = None
    change: str | None = Field(default=None, max_length=MAX_USER_TEXT_CHARS)  # U3-D1
