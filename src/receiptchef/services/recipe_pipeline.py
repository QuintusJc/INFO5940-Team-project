"""Recipe pipeline (C-09): bounded generate-check-revise loop (BR-G1 to BR-G10, BR-B1 to BR-B5,
PU3-1). Python decides every step and the final status; the model only proposes plans."""

from __future__ import annotations

import time
from collections.abc import Callable

from receiptchef.domain.calories import apply_totals
from receiptchef.domain.checks import (
    changes_from_request,
    check_plan,
    is_blocking,
)
from receiptchef.domain.dietary import DietaryTerms, conflicting_options
from receiptchef.domain.models import (
    DIETARY_LABELS,
    CheckProblem,
    DietaryOption,
    ErrorKind,
    MealPlan,
)
from receiptchef.domain.reference_search import ReferenceData, ReferenceDish, find_references
from receiptchef.domain.requests import PlanRequest
from receiptchef.domain.results import PipelineResult
from receiptchef.infra.llm_client import LLMClient
from receiptchef.infra.logging_setup import log_event
from receiptchef.services.prompts import (
    GenerationSchema,
    generation_prompt,
    revision_prompt,
    to_meal_plan,
)

__all__ = [
    "MAX_CALLS",
    "PlanRequest",
    "RecipePipeline",
    "missing_ingredients",
    "plan_b_explanation",
]

MAX_CALLS = 3  # FR-5.6: 1 generation + 2 revisions
ProgressCallback = Callable[[int, int], None]


def missing_ingredients(plan: MealPlan) -> list[str]:
    """Unique names of `additional` ingredients in plan order (BR-B5, U3-D11)."""
    seen: set[str] = set()
    names: list[str] = []
    for dish in plan.dishes:
        for ingredient in dish.ingredients:
            key = ingredient.name.casefold()
            if ingredient.source == "additional" and key not in seen:
                seen.add(key)
                names.append(ingredient.name)
    return names


def kept_sentence(request: PlanRequest) -> str | None:
    options = [DIETARY_LABELS[o] for o in DietaryOption if o in request.dietary.options]
    if not options:
        return None
    return f"Your dietary preferences ({', '.join(options)}) were kept."


def plan_b_explanation(model_text: str | None, changes: list[str], request: PlanRequest) -> str:
    """BR-B4, U3-D10: the model's explanation or the change list, plus a Python sentence."""
    text = (model_text or "").strip()
    if not text:
        text = "Your request couldn't be fully met: " + "; ".join(changes) + "."
    kept = kept_sentence(request)
    return f"{text} {kept}" if kept else text


class RecipePipeline:
    def __init__(self, llm: LLMClient, reference: ReferenceData, terms: DietaryTerms) -> None:
        self._llm = llm
        self._reference = reference
        self._terms = terms

    def do_not_use(self, request: PlanRequest) -> list[str]:
        """Confirmed items that conflict with the dietary preferences (BR-T7)."""
        if request.confirmed is None:
            return []
        selected = request.dietary.options
        return [
            name
            for name in request.confirmed.items
            if conflicting_options(name, selected, self._terms)
        ]

    def run(
        self, request: PlanRequest, on_progress: ProgressCallback | None = None
    ) -> PipelineResult:
        started = time.monotonic()
        result = self._run(request, on_progress)
        log_event(  # BR-G9: once per run, counts and kinds only
            "pipeline",
            "generate",
            int((time.monotonic() - started) * 1000),
            revisions=max(result.generation_calls - 1, 0),
            error_kind=result.error_kind,
        )
        return result

    def _run(self, request: PlanRequest, on_progress: ProgressCallback | None) -> PipelineResult:
        names = list(request.confirmed.items) if request.confirmed is not None else []
        references: list[ReferenceDish] = find_references(
            request.preferences.cuisine, names, self._reference
        )
        avoid = self.do_not_use(request)
        latest: tuple[MealPlan, list[CheckProblem], GenerationSchema] | None = None
        format_error = False
        last_error: ErrorKind | None = None
        calls = 0
        while calls < MAX_CALLS:  # PU3-1: the only path to the model
            calls += 1
            if on_progress is not None:
                on_progress(calls, MAX_CALLS)
            if calls == 1:
                prompt = generation_prompt(request, references, avoid)
            else:
                previous_plan = latest[0] if latest is not None else None
                previous_problems = latest[1] if latest is not None else []
                prompt = revision_prompt(
                    request, previous_plan, previous_problems, format_error, references, avoid
                )
            response = self._llm.text_json(prompt, GenerationSchema)
            if response.status == "unavailable":  # BR-G4
                return PipelineResult(
                    status="unavailable", generation_calls=calls, error_kind=response.error_kind
                )
            if response.status == "invalid_output" or response.value is None:  # BR-G5
                last_error = response.error_kind or "validation"
                format_error = True
                continue
            format_error = False
            schema = response.value
            plan, problems = apply_totals(to_meal_plan(schema))
            problems = problems + check_plan(
                plan, request, self._terms, list(schema.other_restriction_conflicts)
            )
            latest = (plan, problems, schema)
            if not problems:  # BR-G6
                return self._success(plan, schema, calls)
        return self._after_last_call(request, latest, calls, last_error)

    @staticmethod
    def _success(plan: MealPlan, schema: GenerationSchema, calls: int) -> PipelineResult:
        if schema.outcome == "insufficient_ingredients":  # BR-B5
            return PipelineResult(
                status="insufficient_ingredients",
                plan=plan,
                missing_ingredients=missing_ingredients(plan),
                generation_calls=calls,
            )
        return PipelineResult(status="ok", plan=plan, generation_calls=calls)

    @staticmethod
    def _after_last_call(
        request: PlanRequest,
        latest: tuple[MealPlan, list[CheckProblem], GenerationSchema] | None,
        calls: int,
        last_error: ErrorKind | None,
    ) -> PipelineResult:
        if latest is None:  # BR-G5, U3-D7: never a valid plan
            return PipelineResult(
                status="unavailable", generation_calls=calls, error_kind=last_error or "validation"
            )
        plan, problems, schema = latest
        if any(is_blocking(p) for p in problems):  # BR-G8: fail closed, no plan
            return PipelineResult(
                status="no_safe_plan", generation_calls=calls, problems_last_attempt=problems
            )
        changes = changes_from_request(problems)  # BR-B1, BR-B2
        plan_b = plan.model_copy(update={"is_plan_b": True, "changes_from_request": changes})
        explanation = plan_b_explanation(schema.conflict_explanation, changes, request)
        if schema.outcome == "insufficient_ingredients":
            return PipelineResult(
                status="insufficient_ingredients",
                plan=plan_b,
                conflict_explanation=explanation,
                missing_ingredients=missing_ingredients(plan_b),
                generation_calls=calls,
                problems_last_attempt=problems,
            )
        return PipelineResult(
            status="plan_b",
            plan=plan_b,
            conflict_explanation=explanation,
            generation_calls=calls,
            problems_last_attempt=problems,
        )
