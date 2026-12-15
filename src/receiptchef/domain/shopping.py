"""Shopping helpers (C-20). U4 creates this file with `additional_items` only; U5 owns it and
adds the shopping list (`unit-of-work.md` Section 3 note)."""

from __future__ import annotations

import re
from collections.abc import Collection
from fractions import Fraction

from receiptchef.domain.followup import DishAdditional
from receiptchef.domain.ingredients import names_match, normalize_name, singular
from receiptchef.domain.models import MealPlan, ShoppingList, ShoppingListItem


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


# --- U5: shopping list (C-20; U5 BR-L1 to BR-L6, Q1 A) -----------------------------------------

_AMOUNT = re.compile(r"^\s*(\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?)(?![\d/.])\s*(.*)$")
UNIT_ALIASES = {
    "tablespoon": "tbsp",
    "tbs": "tbsp",
    "tbl": "tbsp",
    "teaspoon": "tsp",
    "gram": "g",
    "gm": "g",
    "kilogram": "kg",
    "ounce": "oz",
    "pound": "lb",
    "lbs": "lb",
    "milliliter": "ml",
    "liter": "l",
}
COUNT_NOUNS = {
    "cup", "clove", "can", "slice", "piece", "bunch", "stalk", "sprig", "head", "pinch",
    "dash", "fillet", "breast", "thigh", "egg", "jar", "bag", "box", "pack", "package",
    "handful", "leaf", "bottle", "block", "link", "strip", "rib", "ear", "wedge",
}  # fmt: skip


def _unit_key(unit: str) -> str:
    """Unit words before any note: "can (15 oz), drained" -> "can" (U5-D13)."""
    main = re.split(r"[(,]", unit, maxsplit=1)[0]
    words = [singular(w) for w in re.sub(r"[^a-z ]+", " ", main.casefold()).split()]
    return " ".join(UNIT_ALIASES.get(w, w) for w in words)


def parse_quantity(text: str) -> tuple[Fraction, str] | None:
    """Leading amount and the unit key, or None when the text has no leading number."""
    match = _AMOUNT.match(text)
    if match is None:
        return None
    number, unit = match.groups()
    whole, _, part = number.partition(" ")
    try:
        amount = Fraction(whole) + (Fraction(part) if part else 0)
    except ZeroDivisionError:  # "2/0 cup" from the model: keep as text
        return None
    return amount, _unit_key(unit)


def _number(value: Fraction) -> str:
    if value.denominator == 1:
        return str(value.numerator)
    return f"{float(value):.2f}".rstrip("0").rstrip(".")


def _unit_text(key: str, total: Fraction) -> str:
    if total > 1 and key in COUNT_NOUNS:
        if key == "leaf":
            return "leaves"
        return key + ("es" if key.endswith(("ch", "sh", "s", "x")) else "s")
    return key


def combine_quantities(quantities: list[str]) -> str:
    """Sum amounts with the same unit; keep different units and free text side by side (BR-L3)."""
    totals: dict[str, Fraction] = {}
    first: dict[str, str] = {}
    count: dict[str, int] = {}
    others: list[str] = []
    for text in quantities:
        parsed = parse_quantity(text)
        if parsed is None:
            cleaned = " ".join(text.split())
            if cleaned and cleaned.casefold() not in {o.casefold() for o in others}:
                others.append(cleaned)
            continue
        amount, unit = parsed
        totals[unit] = totals.get(unit, Fraction(0)) + amount
        first.setdefault(unit, " ".join(text.split()))
        count[unit] = count.get(unit, 0) + 1
    parts = [
        first[unit] if count[unit] == 1 else f"{_number(total)} {_unit_text(unit, total)}".strip()
        for unit, total in totals.items()
    ]  # an amount seen once keeps its text (U5-D13)
    return " + ".join(parts + others) or "as needed"


def shopping_key(name: str) -> str:
    """One line per ingredient (BR-L2): U2's duplicate key."""
    return normalize_name(name)


def build_shopping_list(
    plan: MealPlan,
    confirmed: list[str] | None = None,
    marks: Collection[str] = (),
    unmarked: Collection[str] = (),
) -> ShoppingList:
    """Derived from the current plan every time (BR-L1); marks are kept by key (BR-L6)."""
    names: dict[str, str] = {}
    amounts: dict[str, list[str]] = {}
    hints: dict[str, str | None] = {}
    for dish in plan.dishes:
        for item in dish.ingredients:
            key = shopping_key(item.name) or item.name.casefold()
            names.setdefault(key, item.name)
            amounts.setdefault(key, []).append(item.quantity)
            if not hints.get(key) and item.store_unit_hint and item.store_unit_hint.strip():
                hints[key] = item.store_unit_hint.strip()
    to_buy: list[ShoppingListItem] = []
    have: list[ShoppingListItem] = []
    for key, name in names.items():
        auto = (
            bool(confirmed)
            and key not in unmarked
            and any(names_match(name, c) for c in confirmed or [])
        )
        marked = auto or key in marks
        line = ShoppingListItem(
            name=name,
            combined_quantity=combine_quantities(amounts[key]),
            store_unit_hint=hints.get(key),
            already_have=marked,
            auto_marked=auto,
        )
        (have if marked else to_buy).append(line)
    return ShoppingList(to_buy=to_buy, already_have=have)
