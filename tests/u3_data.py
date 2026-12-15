"""Hand-made U3 test data (U3 domain-entities Section 6): small term sets and reference dishes.
Unit tests never use the shipped data files, except the tests that check those files load."""

from __future__ import annotations

import json
from typing import Any

from receiptchef.domain.dietary import DietaryTerms, TermEntry
from receiptchef.domain.models import (
    CalorieRange,
    ConfirmedIngredientList,
    Cuisine,
    DietaryOption,
    DietaryPreferences,
    MealPlan,
    PromptParts,
    RecipePreferences,
)
from receiptchef.domain.reference_search import ReferenceData, ReferenceDish
from receiptchef.domain.requests import PlanRequest
from receiptchef.services.prompts import GeneratedDish, GeneratedIngredient, GenerationSchema

Opt = DietaryOption


def make_terms(**entries: TermEntry) -> DietaryTerms:
    """All 11 options, empty unless given."""
    return DietaryTerms(
        reviewed_by="test",
        options={o: entries.get(o.value, TermEntry()) for o in DietaryOption},
    )


TERMS = make_terms(
    peanuts=TermEntry(terms=["peanut", "satay"], exceptions=["peanut free"]),
    tree_nuts=TermEntry(terms=["nut", "almond"], exceptions=["water chestnut"]),
    dairy=TermEntry(
        terms=["milk", "butter", "cheese"], exceptions=["peanut butter", "coconut milk"]
    ),
    eggs=TermEntry(terms=["egg", "mayonnaise"]),
    gluten=TermEntry(
        terms=["flour", "bread", "noodle", "soy sauce"],
        exceptions=["gluten free bread", "rice noodle", "rice flour"],
    ),
    shellfish=TermEntry(terms=["shrimp", "oyster sauce"]),
    vegetarian=TermEntry(
        terms=["chicken", "fish", "tuna", "broth"],
        exceptions=["vegetable broth"],
        includes=[Opt.NO_PORK, Opt.NO_BEEF, Opt.SHELLFISH],
    ),
    vegan=TermEntry(terms=["honey"], includes=[Opt.VEGETARIAN, Opt.DAIRY, Opt.EGGS]),
    halal=TermEntry(
        terms=["wine", "gelatin", "mirin"],
        exceptions=["wine vinegar", "halal gelatin"],
        includes=[Opt.NO_PORK],
    ),
    no_pork=TermEntry(terms=["pork", "bacon", "ham"], exceptions=["turkey bacon"]),
    no_beef=TermEntry(terms=["beef", "steak", "burger"], exceptions=["tuna steak"]),
)

REFERENCE = ReferenceData(
    dishes=[
        ReferenceDish(
            name="Tomato and egg stir-fry",
            cuisine="chinese",
            typical_ingredients=["eggs", "tomatoes", "green onions", "oil"],
            typical_minutes=15,
        ),
        ReferenceDish(
            name="Egg fried rice",
            cuisine="chinese",
            typical_ingredients=["rice", "eggs", "green onions", "soy sauce"],
            typical_minutes=15,
        ),
        ReferenceDish(
            name="Garlic bok choy",
            cuisine="chinese",
            typical_ingredients=["bok choy", "garlic", "oil"],
            typical_minutes=10,
        ),
        ReferenceDish(
            name="Pasta with tomato sauce",
            cuisine="italian",
            typical_ingredients=["pasta", "tomatoes", "garlic", "olive oil"],
            typical_minutes=25,
        ),
        ReferenceDish(
            name="Guacamole",
            cuisine="mexican",
            typical_ingredients=["avocados", "limes", "onions"],
            typical_minutes=10,
        ),
    ]
)

PREFS = RecipePreferences(
    dish_count=2,
    max_total_minutes=30,
    calorie_range=CalorieRange.NO_PREFERENCE,
    cuisine=Cuisine.CHINESE,
)
NO_DIET = DietaryPreferences(onboarding_state="none")
PEANUTS_HALAL = DietaryPreferences(
    options=frozenset({Opt.PEANUTS, Opt.HALAL}), onboarding_state="saved"
)
CONFIRMED = ConfirmedIngredientList(
    items=["eggs", "tomatoes", "green onions", "rice", "bok choy", "garlic"]
)


def request(
    *,
    confirmed: ConfirmedIngredientList | None = CONFIRMED,
    prefs: RecipePreferences = PREFS,
    dietary: DietaryPreferences = NO_DIET,
    **kw: Any,
) -> PlanRequest:
    return PlanRequest(
        source=kw.pop("source", "generator"),
        confirmed=confirmed,
        preferences=prefs,
        dietary=dietary,
        **kw,
    )


def ing(
    name: str,
    kcal: int = 100,
    source: str = "confirmed",
    tags: list[DietaryOption] | None = None,
    quantity: str = "1 cup",
) -> GeneratedIngredient:
    return GeneratedIngredient.model_validate(
        {
            "name": name,
            "quantity": quantity,
            "estimated_kcal": kcal,
            "source": source,
            "allergen_tags": tags or [],
        }
    )


def dish(
    name: str,
    *ingredients: GeneratedIngredient,
    cuisine: str = "chinese",
    steps: list[str] | None = None,
) -> GeneratedDish:
    return GeneratedDish.model_validate(
        {
            "name": name,
            "cuisine": cuisine,
            "ingredients": list(ingredients),
            "steps": steps or ["Cook everything."],
        }
    )


def plan(
    *dishes: GeneratedDish,
    minutes: int = 25,
    outcome: str = "plan",
    explanation: str | None = None,
    other: list[str] | None = None,
) -> GenerationSchema:
    return GenerationSchema.model_validate(
        {
            "outcome": outcome,
            "dishes": list(dishes),
            "total_minutes": minutes,
            "time_assumptions": ["Rice is already cooked."],
            "conflict_explanation": explanation,
            "other_restriction_conflicts": other or [],
        }
    )


TOMATO_EGG = dish(
    "Tomato and egg stir-fry",
    ing("eggs", 220),
    ing("tomatoes", 40),
    ing("green onions", 10),
    ing("oil", 120, "assumed_pantry"),
)
BOK_CHOY = dish(
    "Garlic bok choy", ing("bok choy", 30), ing("garlic", 15), ing("oil", 80, "assumed_pantry")
)
JOURNEY_A = plan(TOMATO_EGG, BOK_CHOY)


def data_of_prompt(prompt: PromptParts) -> dict[str, Any]:
    """The JSON object inside the prompt's single <data> block."""
    text = prompt.messages[-1].text
    start = text.index("<data>\n") + len("<data>\n")
    end = text.index("\n</data>")
    loaded: dict[str, Any] = json.loads(text[start:end])
    return loaded


def checked(schema: GenerationSchema) -> MealPlan:
    """The plan as the pipeline returns it: converted with totals."""
    from receiptchef.domain.calories import apply_totals
    from receiptchef.services.prompts import to_meal_plan

    return apply_totals(to_meal_plan(schema))[0]
