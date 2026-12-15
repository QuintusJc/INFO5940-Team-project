"""Hand-made U4 test data: a Journey A plan with cream (step 8) and a context builder."""

from __future__ import annotations

from typing import Any

from receiptchef.domain.followup import FollowUpContext
from receiptchef.domain.models import (
    CalorieRange,
    ChatTurn,
    ConfirmedIngredientList,
    Cuisine,
    DietaryPreferences,
    MealPlan,
    RecipePreferences,
)
from tests.u3_data import BOK_CHOY, NO_DIET, checked, dish, ing, plan

CONFIRMED_A = ConfirmedIngredientList(
    items=["eggs", "tomatoes", "green onions", "cream", "milk", "bok choy", "garlic", "rice"]
)
PREFS_A = RecipePreferences(
    dish_count=2,
    max_total_minutes=30,
    calorie_range=CalorieRange.NO_PREFERENCE,
    cuisine=Cuisine.CHINESE,
)
CREAMY_EGGS = dish(
    "Creamy scrambled eggs with tomato",
    ing("eggs", 220),
    ing("cream", 200),
    ing("tomatoes", 40),
    ing("oil", 40, "assumed_pantry"),
    steps=[
        "Beat the eggs with the cream.",
        "Heat the oil.",
        "Cook the eggs slowly.",
        "Add tomato.",
    ],
)
MILKY_EGGS = dish(
    "Creamy scrambled eggs with tomato",
    ing("eggs", 220),
    ing("milk", 60),
    ing("tomatoes", 40),
    ing("oil", 40, "assumed_pantry"),
    steps=["Beat the eggs with the milk.", "Heat the oil.", "Cook the eggs slowly.", "Add tomato."],
)
PLAN_A_SCHEMA = plan(CREAMY_EGGS, BOK_CHOY)
PLAN_A: MealPlan = checked(PLAN_A_SCHEMA)
PLAN_A_MILK = plan(MILKY_EGGS, BOK_CHOY)


def context(
    p: MealPlan = PLAN_A,
    dietary: DietaryPreferences = NO_DIET,
    conversation: list[ChatTurn] | None = None,
    **kw: Any,
) -> FollowUpContext:
    return FollowUpContext(
        plan=p,
        confirmed=kw.pop("confirmed", CONFIRMED_A),
        preferences=kw.pop("preferences", PREFS_A),
        dietary=dietary,
        conversation=conversation or [],
        **kw,
    )
