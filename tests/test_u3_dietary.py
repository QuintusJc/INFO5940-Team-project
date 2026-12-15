"""Dietary check (C-18): TP-U3-3, BR-T1 to BR-T3, US-PLB-03 Scenario 1, loader (U3-D4)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from receiptchef.domain.calories import apply_totals
from receiptchef.domain.checks import check_plan
from receiptchef.domain.dietary import (
    DietaryTerms,
    TermEntry,
    conflicting_options,
    find_conflicts,
    text_words,
)
from receiptchef.domain.models import DietaryOption, DietaryPreferences, MealPlan
from receiptchef.domain.requests import PlanRequest
from receiptchef.infra.data_loader import DIETARY_TERMS_PATH, DataFileError, load_dietary_terms
from receiptchef.services.prompts import GenerationSchema, to_meal_plan
from tests.strategies import dietary_terms, generation_schemas, plan_requests
from tests.u3_data import PEANUTS_HALAL, TERMS, Opt, dish, ing, make_terms, plan

ALL = frozenset(DietaryOption)


def conflicts(text: str, *options: DietaryOption) -> set[str]:
    return {o.value for o in conflicting_options(text, frozenset(options) or ALL, TERMS)}


def prefs(*options: DietaryOption) -> DietaryPreferences:
    return DietaryPreferences(options=frozenset(options), onboarding_state="saved")


def to_plan(schema: GenerationSchema) -> MealPlan:
    return apply_totals(to_meal_plan(schema))[0]


def test_text_words() -> None:
    assert text_words("Eggs, 2 LARGE!") == ["egg", "large"]
    assert text_words("crème fraîche") == ["crème", "fraîche"]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("eggplant stir-fry", set()),  # whole words only (Q8 A)
        ("2 eggs", {"eggs", "vegan"}),
        ("peanut butter", {"peanuts"}),  # not dairy: dairy exception
        ("Peanut-free cookies", set()),
        ("gluten free bread", set()),  # longest exception first
        ("tuna steak", {"vegetarian", "vegan"}),  # no_beef exception never hides tuna
        ("wine vinegar", set()),
        ("cooking wine", {"halal"}),
        ("halal gelatin", set()),
        ("turkey bacon", set()),
        ("bacon bits", {"no_pork", "halal", "vegetarian", "vegan"}),
        ("water chestnut", set()),
        ("rice noodles", set()),
        ("egg noodles", {"eggs", "vegan", "gluten"}),
        ("vegetable broth", set()),
        ("chicken broth", {"vegetarian", "vegan"}),
        ("hamburger", set()),  # 'ham' is a whole word only
    ],
)
def test_examples(text: str, expected: set[str]) -> None:
    assert conflicts(text) == expected


def test_exceptions_are_per_option() -> None:
    """'peanut butter' is a dairy exception only: the peanut option still sees 'peanut'."""
    assert conflicts("peanut butter", Opt.PEANUTS, Opt.DAIRY) == {"peanuts"}


def test_journey_b_peanut_examples() -> None:
    """US-PLB-03 Scenario 1: dish name, ingredient (all sources) and step are all caught."""
    schema = plan(
        dish(
            "Satay noodles",
            ing("peanut sauce", 200, "additional"),
            ing("peanuts", 100, "assumed_pantry"),
            ing("rice noodles", 300),
            steps=["Boil the noodles.", "Top with crushed peanuts."],
        )
    )
    problems = find_conflicts(to_plan(schema), PEANUTS_HALAL, TERMS)
    details = [p.detail for p in problems]
    assert details == [
        "Dish 1 name 'Satay noodles' conflicts with Peanuts ('satay').",
        "Dish 1 ingredient 'peanut sauce' conflicts with Peanuts ('peanut').",
        "Dish 1 ingredient 'peanuts' conflicts with Peanuts ('peanut').",
        "Dish 1 step 2 conflicts with Peanuts ('peanut').",
    ]
    assert all(p.kind == "dietary" and p.dish_index == 0 for p in problems)


def test_model_tag_alone_is_a_conflict() -> None:
    schema = plan(dish("Mystery", ing("house sauce", tags=[Opt.PEANUTS])))
    problems = find_conflicts(to_plan(schema), prefs(Opt.PEANUTS), TERMS)
    assert [p.detail for p in problems] == [
        "Dish 1 ingredient 'house sauce' conflicts with Peanuts (tagged Peanuts)."
    ]


def test_tag_of_included_option_counts() -> None:
    schema = plan(dish("Toast", ing("spread", tags=[Opt.DAIRY])))
    assert find_conflicts(to_plan(schema), prefs(Opt.VEGAN), TERMS)
    assert not find_conflicts(to_plan(schema), prefs(Opt.HALAL), TERMS)


def test_no_options_no_problems() -> None:
    schema = plan(dish("Peanut pork", ing("peanuts"), ing("pork")))
    assert find_conflicts(to_plan(schema), DietaryPreferences(onboarding_state="none"), TERMS) == []


def _contains_conflict(p: MealPlan, dietary: DietaryPreferences, terms: DietaryTerms) -> bool:
    for d in p.dishes:
        texts = [d.name, *d.steps, *(i.name for i in d.ingredients)]
        for option in dietary.options:
            covered = terms.options_to_check(option)
            if any(t in covered for i in d.ingredients for t in i.allergen_tags):
                return True
            if any(conflicting_options(t, frozenset({option}), terms) for t in texts):
                return True
    return False


@given(generation_schemas(), plan_requests(), dietary_terms())
def test_tp_u3_3_conflict_always_found(
    schema: GenerationSchema, request: PlanRequest, terms: DietaryTerms
) -> None:
    p = to_plan(schema)
    problems = check_plan(p, request, terms)
    if _contains_conflict(p, request.dietary, terms):
        assert any(x.kind == "dietary" for x in problems)


@given(st.sampled_from(sorted(DietaryOption)))
def test_options_to_check_starts_with_option(option: DietaryOption) -> None:
    assert TERMS.options_to_check(option)[0] == option


def test_vegan_includes_recursively() -> None:
    covered = set(TERMS.options_to_check(Opt.VEGAN))
    assert {Opt.VEGETARIAN, Opt.DAIRY, Opt.EGGS, Opt.NO_PORK, Opt.NO_BEEF, Opt.SHELLFISH} <= covered


def test_terms_validation() -> None:
    with pytest.raises(ValueError, match="missing options"):
        DietaryTerms(options={Opt.PEANUTS: TermEntry()})
    with pytest.raises(ValueError, match="includes cycle"):
        make_terms(
            vegan=TermEntry(includes=[Opt.VEGETARIAN]), vegetarian=TermEntry(includes=[Opt.VEGAN])
        )
    with pytest.raises(ValueError, match="without letters"):
        make_terms(eggs=TermEntry(terms=["123"]))


@given(dietary_terms())
def test_tp_u3_7_terms_round_trip(terms: DietaryTerms) -> None:
    assert DietaryTerms.model_validate_json(terms.model_dump_json()) == terms


def test_shipped_file_is_reviewed_and_loads() -> None:
    terms = load_dietary_terms()
    assert terms.reviewed_by
    assert set(terms.options) == set(DietaryOption)
    for phrase in ["breaded", "batter", "pita", "naan", "flatbread", "tempura", "pizza"]:
        assert phrase in terms.options[Opt.GLUTEN].terms
    for phrase in ["hamburger", "burger", "meatball"]:
        assert phrase in terms.options[Opt.NO_BEEF].terms


def test_shipped_file_team_decisions() -> None:
    """Team review 2026-12-15: coconut not a tree nut; wine vinegar, vanilla extract and fish
    allowed for halal; Chinese cooking wines blocked for halal."""
    terms = load_dietary_terms()

    def hit(text: str, option: DietaryOption) -> bool:
        return bool(conflicting_options(text, frozenset({option}), terms))

    assert not hit("coconut milk", Opt.TREE_NUTS)
    assert not hit("red wine vinegar", Opt.HALAL)
    assert not hit("vanilla extract", Opt.HALAL)
    for option in (Opt.HALAL, Opt.NO_PORK, Opt.NO_BEEF):
        assert not hit("salmon fillet", option)
    for wine in ("Shaoxing wine", "mirin", "rice wine"):
        assert hit(wine, Opt.HALAL)
    assert hit("pita bread", Opt.GLUTEN) and hit("burger buns", Opt.NO_BEEF)


def test_loader_rejects_unreviewed(tmp_path: Path) -> None:
    raw = json.loads(DIETARY_TERMS_PATH.read_text(encoding="utf-8"))
    raw["reviewed_by"] = None
    path = tmp_path / "terms.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(DataFileError, match="not been reviewed"):
        load_dietary_terms(path)
    raw["reviewed_by"] = "  "
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(DataFileError):
        load_dietary_terms(path)


def test_loader_rejects_bad_file(tmp_path: Path) -> None:
    path = tmp_path / "terms.json"
    path.write_text('{"format_version": 1, "reviewed_by": "x", "options": {}}', encoding="utf-8")
    with pytest.raises(DataFileError, match="expected format"):
        load_dietary_terms(path)
