"""Calories (C-16): TP-U3-1 and BR-C1 to BR-C3 examples."""

from __future__ import annotations

from hypothesis import given

from receiptchef.domain.calories import apply_totals, display_kcal, display_total_kcal
from receiptchef.domain.models import MealPlan
from receiptchef.services.prompts import GenerationSchema, to_meal_plan
from tests.strategies import generation_schemas, meal_plans
from tests.u3_data import JOURNEY_A, dish, ing, plan


@given(meal_plans())
def test_tp_u3_1_totals_are_sums(p: MealPlan) -> None:
    result, _ = apply_totals(p)
    for d in result.dishes:
        assert d.kcal == sum(i.estimated_kcal for i in d.ingredients)
    assert result.total_kcal == sum(d.kcal or 0 for d in result.dishes)


@given(generation_schemas())
def test_tp_u3_1_model_values_never_used(schema: GenerationSchema) -> None:
    result, problems = apply_totals(to_meal_plan(schema))
    assert result.total_kcal == sum(i.estimated_kcal for d in schema.dishes for i in d.ingredients)
    over = [i for d in schema.dishes for i in d.ingredients if i.estimated_kcal > 3000]
    assert len([p for p in problems if "impossible calorie estimate" in p.detail]) == len(over)


def test_journey_a_totals() -> None:
    result, problems = apply_totals(to_meal_plan(JOURNEY_A))
    assert [d.kcal for d in result.dishes] == [390, 125]
    assert result.total_kcal == 515
    assert problems == []


def test_450_plus_520_is_970() -> None:
    schema = plan(dish("A", ing("rice", 450)), dish("B", ing("eggs", 520)))
    result, _ = apply_totals(to_meal_plan(schema))
    assert result.total_kcal == 970
    assert display_total_kcal(970) == "about 970 kcal in total (approximate)"


def test_impossible_dish_total() -> None:
    schema = plan(dish("A", *[ing(f"x{i}", 2500) for i in range(3)]))
    _, problems = apply_totals(to_meal_plan(schema))
    assert [p.kind for p in problems] == ["invalid_estimate"]
    assert "7500" in problems[0].detail


def test_display() -> None:
    assert display_kcal(513) == "about 513 kcal (approximate)"
    assert display_total_kcal(1250) == "about 1,250 kcal in total (approximate)"
