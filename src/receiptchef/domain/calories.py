"""Calorie totals and display (C-16; BR-C1 to BR-C3, U3-D23). Python owns every total."""

from __future__ import annotations

from receiptchef.domain.models import CheckProblem, MealPlan

MAX_INGREDIENT_KCAL = 3000
MAX_DISH_KCAL = 6000


def apply_totals(plan: MealPlan) -> tuple[MealPlan, list[CheckProblem]]:
    """Set each dish `kcal` and the plan `total_kcal`; flag impossible estimates (BR-C2)."""
    problems: list[CheckProblem] = []
    dishes = []
    for i, dish in enumerate(plan.dishes):
        for ingredient in dish.ingredients:
            if ingredient.estimated_kcal > MAX_INGREDIENT_KCAL:
                problems.append(
                    CheckProblem(
                        kind="invalid_estimate",
                        dish_index=i,
                        detail=(
                            f"Dish {i + 1} ingredient '{ingredient.name}' has an impossible "
                            f"calorie estimate ({ingredient.estimated_kcal} kcal)."
                        ),
                    )
                )
        kcal = sum(ingredient.estimated_kcal for ingredient in dish.ingredients)
        if kcal > MAX_DISH_KCAL:
            problems.append(
                CheckProblem(
                    kind="invalid_estimate",
                    dish_index=i,
                    detail=f"Dish {i + 1} has an impossible calorie total ({kcal} kcal).",
                )
            )
        dishes.append(dish.model_copy(update={"kcal": kcal}))
    total = sum(d.kcal or 0 for d in dishes)
    return plan.model_copy(update={"dishes": dishes, "total_kcal": total}), problems


def display_kcal(value: int) -> str:
    return f"about {value:,} kcal (approximate)"


def display_total_kcal(value: int) -> str:
    return f"about {value:,} kcal in total (approximate)"
