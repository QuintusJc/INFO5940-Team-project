"""Shopping helpers (C-20). U4 creates this file with `additional_items` only; U5 owns it and
adds the shopping list (`unit-of-work.md` Section 3 note)."""

from __future__ import annotations

from receiptchef.domain.followup import DishAdditional
from receiptchef.domain.models import MealPlan


def additional_items(plan: MealPlan) -> list[DishAdditional]:
    """Items to buy and assumed pantry items per dish, plan order (US-FUP-07, D-5)."""
    return [
        DishAdditional(
            dish_index=i,
            dish_name=dish.name,
            to_buy=[x for x in dish.ingredients if x.source == "additional"],
            pantry=[x for x in dish.ingredients if x.source == "assumed_pantry"],
        )
        for i, dish in enumerate(plan.dishes)
    ]
