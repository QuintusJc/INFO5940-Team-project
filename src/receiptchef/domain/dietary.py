"""Dietary conflict check (C-18; BR-T1 to BR-T3, U3-D3, U3-D5, U3-D6, U3-D20).

The term list is team-reviewed data (`data/dietary_terms.json`); the loader refuses an
unreviewed file (U3-D4). This module never decides that a conflict is acceptable.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Literal

from pydantic import Field, model_validator

from receiptchef.domain.ingredients import singular
from receiptchef.domain.models import (
    DIETARY_LABELS,
    CheckProblem,
    DietaryOption,
    DietaryPreferences,
    FrozenModel,
    MealPlan,
)

_NOT_LETTER = re.compile(r"[\W\d_]+")
Phrase = tuple[str, ...]


def text_words(text: str) -> list[str]:
    """Letters-only words, case-folded, each made singular (BR-T1)."""
    return [singular(w) for w in _NOT_LETTER.sub(" ", text.casefold()).split()]


class TermEntry(FrozenModel):
    terms: list[str] = Field(default_factory=list)
    exceptions: list[str] = Field(default_factory=list)
    includes: list[DietaryOption] = Field(default_factory=list)

    @model_validator(mode="after")
    def _phrases_have_words(self) -> TermEntry:
        for phrase in [*self.terms, *self.exceptions]:
            if not text_words(phrase):
                raise ValueError(f"term or exception without letters: {phrase!r}")
        return self


class DietaryTerms(FrozenModel):
    format_version: Literal[1] = 1
    reviewed_by: str | None = None
    notes: list[str] = Field(default_factory=list)
    options: dict[DietaryOption, TermEntry]

    @model_validator(mode="after")
    def _complete_and_acyclic(self) -> DietaryTerms:
        missing = set(DietaryOption) - set(self.options)
        if missing:
            raise ValueError(f"missing options: {sorted(missing)}")
        for start in DietaryOption:
            self._expand(start, ())
        return self

    def _expand(
        self, option: DietaryOption, path: tuple[DietaryOption, ...]
    ) -> list[DietaryOption]:
        if option in path:
            raise ValueError(f"includes cycle at {option.value}")
        result = [option]
        for included in self.options[option].includes:
            for found in self._expand(included, (*path, option)):
                if found not in result:
                    result.append(found)
        return result

    def options_to_check(self, option: DietaryOption) -> list[DietaryOption]:
        """The option plus everything it includes, recursively (U3-D6)."""
        return self._expand(option, ())


def _phrase(text: str) -> Phrase:
    return tuple(text_words(text))


def _mask(words: list[str], exceptions: list[Phrase]) -> list[str | None]:
    """Remove exception phrases, longest first; a removed phrase leaves a gap (U3-D20)."""
    masked: list[str | None] = list(words)
    for exc in sorted(exceptions, key=len, reverse=True):
        n = len(exc)
        i = 0
        while i + n <= len(masked):
            if tuple(masked[i : i + n]) == exc:
                masked[i : i + n] = [None] * n
                i += n
            else:
                i += 1
    return masked


def _has(masked: list[str | None], term: Phrase) -> bool:
    n = len(term)
    return any(tuple(masked[i : i + n]) == term for i in range(len(masked) - n + 1))


def matched_terms(text: str, option: DietaryOption, terms: DietaryTerms) -> list[str]:
    """Terms of `option` and its includes found in `text`, each option with its own
    exceptions only (BR-T2)."""
    words = text_words(text)
    found: list[str] = []
    for checked in terms.options_to_check(option):
        entry = terms.options[checked]
        masked = _mask(words, [_phrase(e) for e in entry.exceptions])
        for term in entry.terms:
            if _has(masked, _phrase(term)) and term not in found:
                found.append(term)
    return found


def conflicting_options(
    text: str, selected: frozenset[DietaryOption], terms: DietaryTerms
) -> dict[DietaryOption, list[str]]:
    """Selected options (enum order) that `text` conflicts with, and the matched terms."""
    result: dict[DietaryOption, list[str]] = {}
    for option in DietaryOption:
        if option in selected:
            found = matched_terms(text, option, terms)
            if found:
                result[option] = found
    return result


def _texts(plan: MealPlan) -> Iterator[tuple[int, str, str, list[DietaryOption]]]:
    """(dish index, label, text, model tags) for every checked text (U3-D3)."""
    for i, dish in enumerate(plan.dishes):
        yield i, f"Dish {i + 1} name '{dish.name}'", dish.name, []
        for ingredient in dish.ingredients:
            yield (
                i,
                f"Dish {i + 1} ingredient '{ingredient.name}'",
                ingredient.name,
                list(ingredient.allergen_tags),
            )
        for n, step in enumerate(dish.steps, start=1):
            yield i, f"Dish {i + 1} step {n}", step, []


def find_conflicts(
    plan: MealPlan, dietary: DietaryPreferences, terms: DietaryTerms
) -> list[CheckProblem]:
    """One `dietary` problem per conflicting text: term match or model tag (BR-T2, BR-T3)."""
    selected = dietary.options
    if not selected:
        return []
    problems: list[CheckProblem] = []
    for dish_index, label, text, tags in _texts(plan):
        reasons: dict[DietaryOption, list[str]] = {
            option: [f"'{t}'" for t in found]
            for option, found in conflicting_options(text, selected, terms).items()
        }
        for option in DietaryOption:
            if option not in selected:
                continue
            covered = terms.options_to_check(option)
            for tag in tags:
                if tag in covered:
                    reasons.setdefault(option, []).append(f"tagged {DIETARY_LABELS[tag]}")
        if reasons:
            parts = [
                f"{DIETARY_LABELS[o]} ({', '.join(reasons[o])})"
                for o in DietaryOption
                if o in reasons
            ]
            problems.append(
                CheckProblem(
                    kind="dietary",
                    dish_index=dish_index,
                    detail=f"{label} conflicts with {'; '.join(parts)}.",
                )
            )
    return problems
