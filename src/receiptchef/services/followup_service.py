"""Follow-up service (C-10): fixed button routing and chat (U4 business-logic-model Sections
1-2; BR-A1 to BR-A9, BR-H1 to BR-H6, BR-R5; PU4-1 to PU4-3)."""

from __future__ import annotations

import time
from collections.abc import Callable

from receiptchef.domain.calories import apply_totals
from receiptchef.domain.checks import changes_from_request, check_plan, is_blocking
from receiptchef.domain.dietary import DietaryTerms, conflicting_options
from receiptchef.domain.followup import (
    FollowUpContext,
    change_text,
    drop_dishes,
    new_preferences,
    validate_action,
)
from receiptchef.domain.models import (
    DIETARY_LABELS,
    MAX_USER_TEXT_CHARS,
    DietaryOption,
    FollowUpAction,
)
from receiptchef.domain.requests import PlanRequest
from receiptchef.domain.results import FollowUpResult, PipelineResult
from receiptchef.domain.shopping import additional_items
from receiptchef.infra.llm_client import LLMClient
from receiptchef.infra.logging_setup import log_event
from receiptchef.services.prompts import (
    ChatReplySchema,
    ExplanationSchema,
    chat_prompt,
    explain_prompt,
)
from receiptchef.services.recipe_pipeline import RecipePipeline, plan_b_explanation

ProgressCallback = Callable[[int, int], None]
EMPTY_MESSAGE = "Type a question or a change first."
TOO_LONG = "Messages can have at most 500 characters."


def dietary_decline(options: list[DietaryOption]) -> str:
    labels = ", ".join(DIETARY_LABELS[o] for o in options)
    return (
        f"Your saved preferences ({labels}) stay in place, so I can't add that. "
        "You can change them in Settings."
    )


class FollowUpService:
    def __init__(self, llm: LLMClient, pipeline: RecipePipeline, terms: DietaryTerms) -> None:
        self._llm = llm
        self._pipeline = pipeline
        self._terms = terms

    # --- buttons -------------------------------------------------------------------------

    def handle_action(
        self,
        action: FollowUpAction,
        context: FollowUpContext,
        on_progress: ProgressCallback | None = None,
    ) -> FollowUpResult:
        started = time.monotonic()
        result = self._action(action, context, on_progress)
        self._log(action.kind, started, result)
        return result

    def _action(
        self,
        action: FollowUpAction,
        context: FollowUpContext,
        on_progress: ProgressCallback | None,
    ) -> FollowUpResult:
        error = validate_action(action, context.plan)
        if error is not None:  # BR-A9
            return FollowUpResult(kind="declined", text=error)
        plan = context.plan
        if action.kind == "identify_additional":  # BR-A7, D-5
            return FollowUpResult(kind="additional_list", additional=additional_items(plan))
        if action.kind == "explain_step":  # BR-A6
            dish, step = action.dish_index or 0, action.step_index or 0  # validated above
            response = self._llm.text_json(explain_prompt(context, dish, step), ExplanationSchema)
            if response.status != "ok" or response.value is None:
                return FollowUpResult(
                    kind="unavailable", error_kind=response.error_kind or "validation"
                )
            return FollowUpResult(kind="explanation", text=response.value.text)
        prefs = new_preferences(action, context.preferences)
        if action.kind == "change_dish_count" and prefs.dish_count < len(plan.dishes):
            # BR-A3, U4-D5: no model call
            return FollowUpResult(kind="plan_updated", pipeline=self._drop(action, context))
        request = PlanRequest(  # BR-A8
            source="followup",
            confirmed=context.confirmed,
            description=context.description,
            preferences=prefs,
            dietary=context.dietary,
            current_plan=None if action.kind == "other_meals" else plan,
            change=change_text(action, plan),
        )
        return FollowUpResult(
            kind="plan_updated", pipeline=self._pipeline.run(request, on_progress=on_progress)
        )

    def _drop(self, action: FollowUpAction, context: FollowUpContext) -> PipelineResult:
        request = PlanRequest(
            source="followup",
            confirmed=context.confirmed,
            description=context.description,
            preferences=new_preferences(action, context.preferences),
            dietary=context.dietary,
        )
        plan, problems = apply_totals(drop_dishes(context.plan, action.drop_dish_indexes))
        problems = problems + check_plan(plan, request, self._terms)
        if not problems:
            return PipelineResult(status="ok", plan=plan)
        if any(is_blocking(p) for p in problems):
            return PipelineResult(status="no_safe_plan", problems_last_attempt=problems)
        changes = changes_from_request(problems)
        return PipelineResult(
            status="plan_b",
            plan=plan.model_copy(update={"is_plan_b": True, "changes_from_request": changes}),
            conflict_explanation=plan_b_explanation(None, changes, request),
            problems_last_attempt=problems,
        )

    # --- chat ----------------------------------------------------------------------------

    def handle_chat(
        self, text: str, context: FollowUpContext, on_progress: ProgressCallback | None = None
    ) -> FollowUpResult:
        started = time.monotonic()
        result = self._chat(text.strip(), context, on_progress)
        self._log("chat", started, result)
        return result

    def _chat(
        self, text: str, context: FollowUpContext, on_progress: ProgressCallback | None
    ) -> FollowUpResult:
        if not text:  # BR-H1
            return FollowUpResult(kind="declined", text=EMPTY_MESSAGE)
        if len(text) > MAX_USER_TEXT_CHARS:
            return FollowUpResult(kind="declined", text=TOO_LONG)
        response = self._llm.text_json(chat_prompt(context, text), ChatReplySchema)
        if response.status != "ok" or response.value is None:
            return FollowUpResult(
                kind="unavailable", error_kind=response.error_kind or "validation"
            )
        reply = response.value
        change = (reply.change or "").strip()
        if reply.kind == "declined":
            return FollowUpResult(kind="declined", text=reply.text)
        if reply.kind == "answer" or not change:  # U4-D7
            return FollowUpResult(kind="answer", text=reply.text)
        conflicts = conflicting_options(change, context.dietary.options, self._terms)
        if conflicts:  # BR-H4, U4-D8: no pipeline call
            return FollowUpResult(kind="declined", text=dietary_decline(list(conflicts)))
        request = PlanRequest(
            source="followup",
            confirmed=context.confirmed,
            description=context.description,
            preferences=context.preferences,
            dietary=context.dietary,
            current_plan=context.plan,
            change=change,
        )
        return FollowUpResult(
            kind="plan_updated",
            text=reply.text,
            pipeline=self._pipeline.run(request, on_progress=on_progress),
        )

    @staticmethod
    def _log(step: str, started: float, result: FollowUpResult) -> None:  # BR-R5
        calls = result.pipeline.generation_calls if result.pipeline is not None else 0
        error = result.error_kind or (result.pipeline.error_kind if result.pipeline else None)
        log_event(
            "followup",
            step,
            int((time.monotonic() - started) * 1000),
            revisions=max(calls - 1, 0) if result.pipeline is not None else None,
            error_kind=error,
        )
