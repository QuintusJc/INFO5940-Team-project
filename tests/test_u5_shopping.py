"""Shopping list (C-20; U5 BR-L1 to BR-L6): TP-U5-1 to TP-U5-4, TP-U5-6 and examples."""

from __future__ import annotations

from fractions import Fraction

from hypothesis import given
from hypothesis import strategies as st

from receiptchef.domain.models import MealPlan
from receiptchef.domain.shopping import (
    build_shopping_list,
    combine_quantities,
    parse_quantity,
    shopping_key,
)
from tests.strategies import amount_text, amounts, ingredient_words, shopping_plans
from tests.u3_data import checked, dish, ing, plan


def test_parse_quantity() -> None:
    assert parse_quantity("2 cloves") == (Fraction(2), "clove")
    assert parse_quantity("1 1/2 Tablespoons") == (Fraction(3, 2), "tbsp")
    assert parse_quantity("0.5 lb") == (Fraction(1, 2), "lb")
    assert parse_quantity("300g") == (Fraction(300), "g")
    assert parse_quantity("to taste") is None
    assert parse_quantity("2/0 cup") is None
    assert combine_quantities(["2/0 cup", "1 cup"]) == "1 cup + 2/0 cup"


def test_combine_examples() -> None:
    assert combine_quantities(["2 cloves", "3 cloves"]) == "5 cloves"
    assert combine_quantities(["1/2 cup", "1 cup"]) == "1.5 cups"
    assert combine_quantities(["2 tbsp", "1/4 cup"]) == "2 tbsp + 1/4 cup"  # Q1 A
    assert combine_quantities(["2 tablespoons", "1 tbsp"]) == "3 tbsp"
    assert combine_quantities(["to taste", "To taste", "1 tsp"]) == "1 tsp + to taste"
    assert combine_quantities(["1 bunch", "1 bunch"]) == "2 bunches"
    assert combine_quantities(["2", "3"]) == "5"
    assert combine_quantities([]) == "as needed"
    # U5-D13 (found in the live run): notes kept for a single amount, ignored for summing.
    assert combine_quantities(["1 can (15 oz), drained"]) == "1 can (15 oz), drained"
    assert combine_quantities(["1 cup (200 g)", "1/2 cup"]) == "1.5 cups"
    assert combine_quantities(["4 medium (8-inch)"]) == "4 medium (8-inch)"
    assert combine_quantities(["1/2 cup"]) == "1/2 cup"


def with_hint(
    name: str, quantity: str, hint: str | None = None, source: str = "confirmed"
) -> object:
    item = ing(name, 50, source, quantity=quantity)
    return item.model_copy(update={"store_unit_hint": hint})


JOURNEY_D: MealPlan = checked(
    plan(
        dish(
            "Black bean tacos",
            with_hint("black beans", "1 can", "1 can (15 oz)", "additional"),
            with_hint("onion", "1/2", None, "additional"),
            with_hint("garlic", "2 cloves", "1 head", "additional"),
            with_hint("rice", "1 cup", None, "assumed_pantry"),
            cuisine="mexican",
        ),
        dish(
            "Mexican rice",
            with_hint("Rice", "1/2 cup", "1 bag (2 lb)", "assumed_pantry"),
            with_hint("onions", "1/2", None, "additional"),
            with_hint("garlic", "1 clove", None, "additional"),
            cuisine="mexican",
        ),
    )
)


def test_journey_d_combined_list() -> None:
    sl = build_shopping_list(JOURNEY_D)
    lines = {i.name: (i.combined_quantity, i.store_unit_hint) for i in sl.to_buy}
    assert lines == {
        "black beans": ("1 can", "1 can (15 oz)"),
        "onion": ("1", None),
        "garlic": ("3 cloves", "1 head"),
        "rice": ("1.5 cups", "1 bag (2 lb)"),
    }
    assert sl.already_have == []  # no confirmed list: nothing auto-marked (US-PLN-03 Sc. 4)


def test_manual_mark_and_undo() -> None:
    sl = build_shopping_list(JOURNEY_D, marks={"rice", "onion"})
    assert [i.name for i in sl.already_have] == ["onion", "rice"]
    assert all(not i.auto_marked for i in sl.already_have)
    assert [i.name for i in sl.to_buy] == ["black beans", "garlic"]


def test_auto_mark_and_undo() -> None:
    sl = build_shopping_list(JOURNEY_D, confirmed=["Garlic", "rice", "milk"])
    assert {i.name: i.auto_marked for i in sl.already_have} == {"garlic": True, "rice": True}
    undone = build_shopping_list(JOURNEY_D, confirmed=["garlic", "rice"], unmarked={"garlic"})
    assert "garlic" in [i.name for i in undone.to_buy]


def _keys(plan: MealPlan) -> set[str]:
    return {shopping_key(i.name) for d in plan.dishes for i in d.ingredients}


@given(st.lists(amounts(), min_size=1, max_size=6), st.sampled_from(["cup", "clove", "g", ""]))
def test_tp_u5_1_same_unit_sums(values: list[Fraction], unit: str) -> None:
    combined = combine_quantities([f"{amount_text(v)} {unit}".strip() for v in values])
    parsed = parse_quantity(combined)
    assert parsed is not None and parsed[0] == sum(values) and " + " not in combined


@given(shopping_plans(), st.lists(ingredient_words(), max_size=4), st.data())
def test_tp_u5_2_every_ingredient_once(
    p: MealPlan, confirmed: list[str], data: st.DataObject
) -> None:
    keys = sorted(_keys(p))
    marks = data.draw(st.sets(st.sampled_from(keys)) if keys else st.just(set[str]()))
    sl = build_shopping_list(p, confirmed or None, marks=marks)
    lines = [shopping_key(i.name) for i in [*sl.to_buy, *sl.already_have]]
    assert sorted(lines) == keys  # exactly one line each; nothing outside the recipes
    assert all(i.already_have for i in sl.already_have)
    assert not any(i.already_have for i in sl.to_buy)


@given(shopping_plans(), st.lists(ingredient_words(), max_size=4), st.data())
def test_tp_u5_3_marking_never_adds(p: MealPlan, confirmed: list[str], data: st.DataObject) -> None:
    keys = sorted(_keys(p))
    marks = data.draw(st.sets(st.sampled_from(keys)) if keys else st.just(set[str]()))
    extra = data.draw(st.sampled_from(keys)) if keys else ""
    before = build_shopping_list(p, confirmed or None, marks=marks)
    after = build_shopping_list(p, confirmed or None, marks={*marks, extra})
    assert {i.name for i in after.to_buy} <= {i.name for i in before.to_buy}


@given(shopping_plans())
def test_tp_u5_4_no_list_no_auto_marks(p: MealPlan) -> None:
    sl = build_shopping_list(p)
    assert sl.already_have == []
    assert not any(i.auto_marked for i in sl.to_buy)


@given(st.lists(amounts(), min_size=1, max_size=5), st.randoms())
def test_tp_u5_6_single_and_order(values: list[Fraction], rnd: object) -> None:
    texts = [f"{amount_text(v)} cups" for v in values]
    single = parse_quantity(combine_quantities(texts[:1]))
    assert single == (values[0], "cup")
    shuffled = list(texts)
    rnd.shuffle(shuffled)  # type: ignore[attr-defined]
    assert combine_quantities(shuffled) == combine_quantities(texts)
