"""PlanSlot (C-07, U5-D1): one interface over the Generator's or the Planner's plan state.

The Generator slot uses the U1-U4 session keys unchanged; the Planner slot adds `planner_`.
"""

from __future__ import annotations

from typing import Literal

from receiptchef.domain.models import ChatTurn, FollowUpAction, RecipePreferences
from receiptchef.domain.results import FollowUpResult, PipelineResult
from receiptchef.ui.session import SessionStore

SlotName = Literal["generator", "planner"]


class PlanSlot:
    def __init__(self, store: SessionStore, name: SlotName) -> None:
        self.store = store
        self.name: SlotName = name
        self._prefix = "" if name == "generator" else "planner_"

    def _get(self, key: str, default: object) -> object:
        return self.store.raw(self._prefix + key, default)

    def _set(self, key: str, value: object) -> None:
        self.store.set_raw(self._prefix + key, value)

    def _history(self) -> list[PipelineResult]:
        history = self._get("results", [])
        return list(history) if isinstance(history, list) else []

    def current_result(self) -> PipelineResult | None:
        history = self._history()
        return history[-1] if history else None

    def previous_result(self) -> PipelineResult | None:
        history = self._history()
        return history[-2] if len(history) > 1 else None

    def push(self, result: PipelineResult) -> None:
        """A new current plan: explanations and the last notice belong to the old one (U4-D15)."""
        self._set("results", [*self._history(), result])
        self.clear_explanations()
        self.set_followup_notice(None)

    def reset(self) -> None:
        """Planner handoff (BR-O2): history, explanations, notice, pending and chat cleared."""
        for key, empty in (
            ("results", []),
            ("explanations", {}),
            ("followup_notice", None),
            ("pending_followup", None),
            ("conversation", []),
        ):
            self._set(key, empty)

    def recipe_preferences(self) -> RecipePreferences | None:
        value = self._get("recipe_preferences", None)
        return value if isinstance(value, RecipePreferences) else None

    def set_recipe_preferences(self, prefs: RecipePreferences | None) -> None:
        self._set("recipe_preferences", prefs)

    def explanations(self) -> dict[str, str]:
        value = self._get("explanations", {})
        return dict(value) if isinstance(value, dict) else {}

    def add_explanation(self, key: str, text: str) -> None:
        self._set("explanations", {**self.explanations(), key: text})

    def clear_explanations(self) -> None:
        self._set("explanations", {})

    def followup_notice(self) -> FollowUpResult | None:
        value = self._get("followup_notice", None)
        return value if isinstance(value, FollowUpResult) else None

    def set_followup_notice(self, result: FollowUpResult | None) -> None:
        self._set("followup_notice", result)

    def pending_followup(self) -> FollowUpAction | str | None:
        value = self._get("pending_followup", None)
        return value if isinstance(value, FollowUpAction | str) else None

    def set_pending_followup(self, request: FollowUpAction | str | None) -> None:
        self._set("pending_followup", request)

    def conversation(self) -> list[ChatTurn]:
        value = self._get("conversation", [])
        return list(value) if isinstance(value, list) else []

    def append_turn(self, turn: ChatTurn) -> None:
        self._set("conversation", [*self.conversation(), turn])
