"""SessionStore (C-07): typed access to per-browser-session state.

Takes any mutable mapping so tests can use a plain dict; the app passes st.session_state.
"""

from __future__ import annotations

from collections.abc import MutableMapping
from typing import Any, TypeVar, cast

import streamlit as st

from receiptchef.domain.models import (
    ChatTurn,
    ConfirmedIngredientList,
    DietaryPreferences,
    FollowUpAction,
    IngredientRow,
    PreparedImage,
    RecipePreferences,
)
from receiptchef.domain.results import ExtractionResult, FollowUpResult, PipelineResult

T = TypeVar("T")
_PREFIX = "rc_"


class SessionStore:
    def __init__(self, state: MutableMapping[str, Any] | None = None) -> None:
        self._state: MutableMapping[str, Any] = (
            state if state is not None else cast(MutableMapping[str, Any], st.session_state)
        )

    def _get(self, key: str, default: T) -> T:
        value = self._state.get(_PREFIX + key, default)
        return value  # type: ignore[no-any-return]

    def _set(self, key: str, value: object) -> None:
        self._state[_PREFIX + key] = value

    # Dietary preferences (session copy of the saved file, BR-P10)
    def dietary(self) -> DietaryPreferences | None:
        return self._get("dietary", None)

    def set_dietary(self, prefs: DietaryPreferences | None) -> None:
        self._set("dietary", prefs)

    def preferences_changed(self) -> bool:
        return self._get("preferences_changed", False)

    def set_preferences_changed(self, changed: bool) -> None:
        self._set("preferences_changed", changed)

    # Receipt images (in memory only, NFR-2.2)
    def images(self) -> list[PreparedImage]:
        return list(self._get("images", []))

    def set_images(self, images: list[PreparedImage]) -> None:
        self._set("images", list(images))

    def replace_image(self, index: int, image: PreparedImage) -> None:
        images = self.images()
        images[index] = image
        self.set_images(images)

    # [U2] Receipt file names, same order as images(); shown in messages only (U2-D1)
    def image_names(self) -> list[str]:
        return list(self._get("image_names", []))

    def set_image_names(self, names: list[str]) -> None:
        self._set("image_names", list(names))

    def replace_image_name(self, index: int, name: str) -> None:
        names = self.image_names()
        names[index] = name
        self.set_image_names(names)

    # Extraction and review
    def extraction(self) -> ExtractionResult | None:
        return self._get("extraction", None)

    def set_extraction(self, result: ExtractionResult | None) -> None:
        self._set("extraction", result)

    def rows(self) -> list[IngredientRow]:
        return list(self._get("rows", []))

    def set_rows(self, rows: list[IngredientRow]) -> None:
        self._set("rows", list(rows))

    def confirmed_list(self) -> ConfirmedIngredientList | None:
        return self._get("confirmed_list", None)

    def set_confirmed_list(self, lst: ConfirmedIngredientList | None) -> None:
        self._set("confirmed_list", lst)

    def recipe_preferences(self) -> RecipePreferences | None:
        return self._get("recipe_preferences", None)

    def set_recipe_preferences(self, prefs: RecipePreferences | None) -> None:
        self._set("recipe_preferences", prefs)

    # Plans: current and previous (US-FUP-06)
    def current_result(self) -> PipelineResult | None:
        history: list[PipelineResult] = self._get("results", [])
        return history[-1] if history else None

    def previous_result(self) -> PipelineResult | None:
        history: list[PipelineResult] = self._get("results", [])
        return history[-2] if len(history) > 1 else None

    def push_result(self, result: PipelineResult) -> None:
        history: list[PipelineResult] = self._get("results", [])
        self._set("results", [*history, result])

    # Chat (session only)
    def conversation(self) -> list[ChatTurn]:
        return list(self._get("conversation", []))

    def append_turn(self, turn: ChatTurn) -> None:
        self._set("conversation", [*self.conversation(), turn])

    # [U4] Follow-ups (U4 domain-entities Section 4)
    def explanations(self) -> dict[str, str]:
        return dict(self._get("explanations", {}))

    def add_explanation(self, key: str, text: str) -> None:
        self._set("explanations", {**self.explanations(), key: text})

    def clear_explanations(self) -> None:
        self._set("explanations", {})

    def followup_notice(self) -> FollowUpResult | None:
        return self._get("followup_notice", None)

    def set_followup_notice(self, result: FollowUpResult | None) -> None:
        self._set("followup_notice", result)

    def pending_followup(self) -> FollowUpAction | str | None:
        return self._get("pending_followup", None)

    def set_pending_followup(self, request: FollowUpAction | str | None) -> None:
        self._set("pending_followup", request)

    # [U5] Raw access for PlanSlot (U5-D1) and Planner-only state (U5 domain-entities Section 3)
    def raw(self, key: str, default: T) -> T:
        return self._get(key, default)

    def set_raw(self, key: str, value: object) -> None:
        self._set(key, value)

    def planner_description(self) -> str | None:
        return self._get("planner_description", None)

    def set_planner_description(self, text: str | None) -> None:
        self._set("planner_description", text)

    def planner_confirmed(self) -> ConfirmedIngredientList | None:
        return self._get("planner_confirmed", None)

    def set_planner_confirmed(self, lst: ConfirmedIngredientList | None) -> None:
        self._set("planner_confirmed", lst)

    def planner_accepted(self) -> bool:
        return self._get("planner_accepted", False)

    def set_planner_accepted(self, accepted: bool) -> None:
        self._set("planner_accepted", accepted)

    def planner_from_generator(self) -> bool:
        return self._get("planner_from_generator", False)

    def set_planner_from_generator(self, value: bool) -> None:
        self._set("planner_from_generator", value)

    def planner_marks(self) -> set[str]:
        return set(self._get("planner_marks", set()))

    def set_planner_marks(self, keys: set[str]) -> None:
        self._set("planner_marks", set(keys))

    def planner_unmarked(self) -> set[str]:
        return set(self._get("planner_unmarked", set()))

    def set_planner_unmarked(self, keys: set[str]) -> None:
        self._set("planner_unmarked", set(keys))

    # [U1 Could slot] Sample mode (session only, S-D5)
    def sample_mode(self) -> bool:
        return self._get("sample_mode", False)

    def set_sample_mode(self, on: bool) -> None:
        self._set("sample_mode", on)
