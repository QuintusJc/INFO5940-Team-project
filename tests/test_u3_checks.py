"""Checks (C-17): TP-U3-2, TP-U3-4, TP-U3-6 and BR-K1 to BR-K5, BR-B2 examples."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from receiptchef.domain.calories import apply_totals
from receiptchef.domain.checks import (
    changes_from_request,
    check_plan,
    confirmed_match,
    in_range,
    is_blocking,
    purchase_label,
)
from receiptchef.domain.ingredients import names_match
from receiptchef.domain.models import (
    CalorieRange,
    CheckProblem,
    Cuisine,
    MealPlan,
    RecipePreferences,
)
from receiptchef.domain.requests import PlanRequest
from receiptchef.services.prompts import GenerationSchema, to_meal_plan
from tests.strategies import check_problems, generation_schemas, meal_plans, plan_requests
from tests.u3_data import JOURNEY_A, TERMS, TOMATO_EGG, dish, ing, plan, request


def to_plan(schema: GenerationSchema) -> MealPlan:
    return apply_totals(to_meal_plan(schema))[0]


def test_journey_a_passes() -> None:
    assert check_plan(to_plan(JOURNEY_A), request(), TERMS) == []


@pytest.mark.parametrize(
    ("a", "b", "same"),
    [
        ("green onions", "Green Onion", True),
        ("chicken thighs", "chicken", True),
        ("eggs", "large eggs", True),
        ("eggplant", "eggs", False),
        ("rice", "rice vinegar", True),
        ("", "rice", False),
    ],
)
def test_names_match(a: str, b: str, same: bool) -> None:
    assert names_match(a, b) is same
    assert names_match(b, a) is same


def test_each_check_and_order() -> None:
    prefs = RecipePreferences(
        dish_count=3,
        max_total_minutes=15,
        calorie_range=CalorieRange.FROM_400_TO_600,
        cuisine=Cuisine.CHINESE,
    )
    schema = plan(
        TOMATO_EGG,
        dish("Pasta", ing("pasta", 720), cuisine="italian"),
        minutes=25,
    )
    problems = check_plan(to_plan(schema), request(prefs=prefs), TERMS)
    assert [(p.kind, p.detail) for p in problems] == [
        ("dish_count", "2 dishes instead of 3"),
        ("time", "About 25 minutes in total instead of at most 15"),
        ("calories", "Dish 1 is about 390 kcal, outside 400-below 600 kcal"),
        ("calories", "Dish 2 is about 720 kcal, outside 400-below 600 kcal"),
        ("cuisine", "Dish 2 is Italian instead of Chinese"),
        ("unconfirmed_ingredient", problems[5].detail),
    ]
    assert "'pasta'" in problems[5].detail
    assert changes_from_request(problems) == [p.detail for p in problems[:5]]


def test_one_dish_wording() -> None:
    prefs = RecipePreferences(
        dish_count=2,
        max_total_minutes=60,
        calorie_range=CalorieRange.NO_PREFERENCE,
        cuisine=Cuisine.NO_PREFERENCE,
    )
    problems = check_plan(to_plan(plan(TOMATO_EGG)), request(prefs=prefs), TERMS)
    assert [p.detail for p in problems] == ["1 dish instead of 2"]


@pytest.mark.parametrize(
    ("kcal", "wanted", "ok"),
    [
        (399, CalorieRange.BELOW_400, True),
        (400, CalorieRange.BELOW_400, False),
        (400, CalorieRange.FROM_400_TO_600, True),
        (600, CalorieRange.FROM_400_TO_600, False),
        (600, CalorieRange.FROM_600_TO_800, True),
        (800, CalorieRange.FROM_600_TO_800, True),
        (801, CalorieRange.FROM_600_TO_800, False),
        (5000, CalorieRange.NO_PREFERENCE, True),
    ],
)
def test_calorie_ranges(kcal: int, wanted: CalorieRange, ok: bool) -> None:
    assert in_range(kcal, wanted) is ok


def test_planner_without_list_flags_every_confirmed_item() -> None:
    problems = check_plan(to_plan(JOURNEY_A), request(confirmed=None), TERMS)
    assert sum(p.kind == "unconfirmed_ingredient" for p in problems) == 5


def test_other_restriction_conflicts_are_dietary() -> None:
    problems = check_plan(to_plan(JOURNEY_A), request(), TERMS, ["no cilantro", " "])
    assert [p.kind for p in problems] == ["dietary", "dietary"]
    assert (
        problems[0].detail == "The plan conflicts with the user's other restrictions: no cilantro."
    )


@given(generation_schemas(), plan_requests())
def test_tp_u3_2_unconfirmed(schema: GenerationSchema, req: PlanRequest) -> None:
    p = to_plan(schema)
    problems = [x for x in check_plan(p, req, TERMS) if x.kind == "unconfirmed_ingredient"]
    confirmed = req.confirmed.items if req.confirmed else []
    expected = [
        i for d in p.dishes for i in d.ingredients
        if i.source == "confirmed" and not confirmed_match(i.name, confirmed)
    ]  # fmt: skip
    assert len(problems) == len(expected)
    for item in expected:
        assert any(f"'{item.name}'" in x.detail for x in problems)


@given(st.lists(check_problems(), max_size=8))
def test_tp_u3_4_changes(problems: list[CheckProblem]) -> None:
    changes = changes_from_request(problems)
    allowed = [p for p in problems if p.kind in {"time", "calories", "cuisine", "dish_count"}]
    assert changes == [p.detail for p in allowed]  # one per change problem, in order
    blocking_only = [p for p in problems if is_blocking(p)]
    assert changes_from_request(blocking_only) == []


@given(meal_plans())
def test_tp_u3_6_purchase_label(p: MealPlan) -> None:
    additional = any(i.source == "additional" for d in p.dishes for i in d.ingredients)
    assert (purchase_label(p) == "requires_purchases") is additional


def test_is_blocking() -> None:
    for kind in ("dietary", "unconfirmed_ingredient", "invalid_estimate"):
        assert is_blocking(CheckProblem(kind=kind, detail="x"))  # type: ignore[arg-type]
    for kind in ("time", "calories", "cuisine", "dish_count"):
        assert not is_blocking(CheckProblem(kind=kind, detail="x"))  # type: ignore[arg-type]
