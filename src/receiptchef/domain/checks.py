"""Plan checks (C-17; BR-K1 to BR-K7, BR-B2, BR-B3, U3-D8, U3-D19, U3-D23)."""

from __future__ import annotations

from typing import Literal

from receiptchef.domain.dietary import DietaryTerms, find_conflicts
from receiptchef.domain.ingredients import names_match
from receiptchef.domain.models import CalorieRange, CheckProblem, Cuisine, MealPlan
from receiptchef.domain.requests import PlanRequest

BLOCKING: frozenset[str] = frozenset({"dietary", "unconfirmed_ingredient", "invalid_estimate"})
CHANGE_KINDS: frozenset[str] = frozenset({"dish_count", "time", "calories", "cuisine"})
CALORIE_TEXT: dict[CalorieRange, str] = {
    CalorieRange.BELOW_400: "below 400 kcal",
    CalorieRange.FROM_400_TO_600: "400-below 600 kcal",
    CalorieRange.FROM_600_TO_800: "600-800 kcal",
    CalorieRange.NO_PREFERENCE: "no preference",
}
CUISINE_TEXT: dict[Cuisine, str] = {
    Cuisine.CHINESE: "Chinese",
    Cuisine.ITALIAN: "Italian",
    Cuisine.MEXICAN: "Mexican",
    Cuisine.NO_PREFERENCE: "No preference",
}
MAX_FREE_TEXT_CONFLICT_CHARS = 100


def is_blocking(problem: CheckProblem) -> bool:
    """Problems that withhold the plan after the last call (BR-G8, U3-D8)."""
    return problem.kind in BLOCKING


def purchase_label(plan: MealPlan) -> Literal["confirmed_only", "requires_purchases"]:
    """BR-B3: computed in Python for every plan."""
    if any(i.source == "additional" for d in plan.dishes for i in d.ingredients):
        return "requires_purchases"
    return "confirmed_only"


def confirmed_match(name: str, confirmed: list[str]) -> bool:
    return any(names_match(name, c) for c in confirmed)


def in_range(kcal: int, wanted: CalorieRange) -> bool:
    if wanted == CalorieRange.BELOW_400:
        return kcal < 400
    if wanted == CalorieRange.FROM_400_TO_600:
        return 400 <= kcal < 600
    if wanted == CalorieRange.FROM_600_TO_800:
        return 600 <= kcal <= 800
    return True


def _dishes(n: int) -> str:
    return "1 dish" if n == 1 else f"{n} dishes"


def check_plan(
    plan: MealPlan,
    request: PlanRequest,
    terms: DietaryTerms,
    other_restriction_conflicts: list[str] | None = None,
) -> list[CheckProblem]:
    """All checks, in the order dish count, time, calories, cuisine, unconfirmed, dietary.
    `plan` must already have totals (`apply_totals`)."""
    prefs = request.preferences
    problems: list[CheckProblem] = []
    if len(plan.dishes) != prefs.dish_count:  # BR-K4
        problems.append(
            CheckProblem(
                kind="dish_count",
                detail=f"{_dishes(len(plan.dishes))} instead of {prefs.dish_count}",
            )
        )
    if plan.total_minutes > prefs.max_total_minutes:  # BR-K1
        problems.append(
            CheckProblem(
                kind="time",
                detail=(
                    f"About {plan.total_minutes} minutes in total instead of at most "
                    f"{prefs.max_total_minutes}"
                ),
            )
        )
    for i, dish in enumerate(plan.dishes):  # BR-K2
        kcal = (
            dish.kcal if dish.kcal is not None else sum(x.estimated_kcal for x in dish.ingredients)
        )
        if not in_range(kcal, prefs.calorie_range):
            problems.append(
                CheckProblem(
                    kind="calories",
                    dish_index=i,
                    detail=(
                        f"Dish {i + 1} is about {kcal} kcal, outside "
                        f"{CALORIE_TEXT[prefs.calorie_range]}"
                    ),
                )
            )
    if prefs.cuisine != Cuisine.NO_PREFERENCE:  # BR-K3
        for i, dish in enumerate(plan.dishes):
            if dish.cuisine != prefs.cuisine:
                problems.append(
                    CheckProblem(
                        kind="cuisine",
                        dish_index=i,
                        detail=(
                            f"Dish {i + 1} is {CUISINE_TEXT[dish.cuisine]} instead of "
                            f"{CUISINE_TEXT[prefs.cuisine]}"
                        ),
                    )
                )
    confirmed = request.confirmed.items if request.confirmed is not None else []
    for i, dish in enumerate(plan.dishes):  # BR-K5
        for ingredient in dish.ingredients:
            if ingredient.source == "confirmed" and not confirmed_match(ingredient.name, confirmed):
                problems.append(
                    CheckProblem(
                        kind="unconfirmed_ingredient",
                        dish_index=i,
                        detail=(
                            f"Dish {i + 1} ingredient '{ingredient.name}' is marked as from the "
                            "user's list, but it is not on the confirmed list. Mark it as "
                            "assumed_pantry or additional, or use a confirmed item."
                        ),
                    )
                )
    problems.extend(find_conflicts(plan, request.dietary, terms))  # BR-K6
    for conflict in other_restriction_conflicts or []:  # BR-T4
        text = conflict.strip()[:MAX_FREE_TEXT_CONFLICT_CHARS] or "unnamed"
        problems.append(
            CheckProblem(
                kind="dietary",
                detail=f"The plan conflicts with the user's other restrictions: {text}.",
            )
        )
    return problems


def changes_from_request(problems: list[CheckProblem]) -> list[str]:
    """Plan B change list (BR-B2, U3-D23): never dietary, unconfirmed or estimate problems."""
    return [p.detail for p in problems if p.kind in CHANGE_KINDS]
