"""Shared U5 test data: Journey D (Lucia, vegetarian, Mexican) plans in schema form."""

from __future__ import annotations

from receiptchef.domain.models import (
    CalorieRange,
    Cuisine,
    DietaryOption,
    DietaryPreferences,
    RecipePreferences,
)
from receiptchef.services.prompts import GeneratedIngredient, GenerationSchema
from tests.u3_data import dish, ing, plan

VEGETARIAN = DietaryPreferences(
    options=frozenset({DietaryOption.VEGETARIAN}), onboarding_state="saved"
)
PREFS_D = RecipePreferences(
    dish_count=3, max_total_minutes=45, calorie_range=CalorieRange.NO_PREFERENCE,
    cuisine=Cuisine.MEXICAN,
)  # fmt: skip


def item(
    name: str, quantity: str, source: str = "additional", hint: str | None = None
) -> GeneratedIngredient:
    base = ing(name, 60, source, quantity=quantity)
    return base.model_copy(update={"store_unit_hint": hint})


TACOS = dish(
    "Black bean tacos",
    item("black beans", "1 can", hint="1 can (15 oz)"),
    item("onion", "1/2"),
    item("garlic", "2 cloves", hint="1 head"),
    item("tortillas", "6", hint="1 pack"),
    cuisine="mexican",
)
RICE = dish(
    "Mexican rice",
    item("rice", "1 cup", "assumed_pantry", "1 bag (2 lb)"),
    item("onion", "1/2"),
    item("garlic", "1 clove"),
    cuisine="mexican",
)
SALAD = dish("Corn salad", item("corn", "1 can"), item("lime", "1"), cuisine="mexican")
CHICKEN_TACOS = dish(
    "Chicken tacos", item("chicken", "300 g"), item("onion", "1/2"), cuisine="mexican"
)

PLAN_D3: GenerationSchema = plan(TACOS, RICE, SALAD, minutes=40)
PLAN_D2: GenerationSchema = plan(TACOS, RICE, minutes=35)
PLAN_D_MEAT: GenerationSchema = plan(CHICKEN_TACOS, RICE, SALAD, minutes=40)
