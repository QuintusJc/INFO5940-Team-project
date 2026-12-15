"""PlannerService (C-11), PlanSlot and Planner session state: request fields, handoff without a
call, follow-up confirmed list (Q3 A), TP-U5-5."""

from __future__ import annotations

from typing import Any

import pytest
from hypothesis import given

from receiptchef.domain.models import ChatTurn, ConfirmedIngredientList, ShoppingList
from receiptchef.domain.results import FollowUpResult, PipelineResult
from receiptchef.services.planner_service import PlannerService, PlannerState
from receiptchef.services.recipe_pipeline import RecipePipeline
from receiptchef.ui.plan_slot import PlanSlot
from receiptchef.ui.session import SessionStore
from tests.fakes.fake_llm_client import FakeLLMClient, Recorded
from tests.strategies import planner_states, shopping_lists
from tests.u3_data import NO_DIET, REFERENCE, TERMS, data_of_prompt, dish, ing, plan
from tests.u4_data import CONFIRMED_A, PLAN_A, PLAN_A_MILK, PREFS_A


def service(responses: list[Recorded]) -> tuple[PlannerService, FakeLLMClient]:
    fake = FakeLLMClient(responses)
    return PlannerService(RecipePipeline(fake, REFERENCE, TERMS)), fake


PLANNER_EGGS = plan(
    dish("Tomato eggs", ing("eggs", 220, "additional"), ing("oil", 80, "assumed_pantry")),
    dish("Garlic greens", ing("bok choy", 30, "additional"), ing("garlic", 15, "additional")),
)


def test_propose_sends_description_without_list() -> None:
    svc, fake = service([PLANNER_EGGS])
    result = svc.propose("  eggs for two  ", PREFS_A, NO_DIET)
    data = data_of_prompt(fake.prompts[0])
    assert data["planner_description"] == "eggs for two"
    assert data["confirmed_ingredients"] is None
    assert result.status == "ok" and fake.calls == ["text:GenerationSchema"]


def test_propose_flags_confirmed_items_without_list() -> None:
    """U5-D10: from scratch, an item marked "confirmed" is a problem; the pipeline revises."""
    svc, fake = service([PLAN_A_MILK, PLANNER_EGGS])
    result = svc.propose("eggs", PREFS_A, NO_DIET)
    assert result.status == "ok" and len(fake.calls) == 2
    assert "not on the confirmed list" in str(data_of_prompt(fake.prompts[1])["problems"])


def test_from_generator_no_call() -> None:
    svc, fake = service([])
    ok = PipelineResult(status="ok", plan=PLAN_A, generation_calls=1)
    state = svc.from_generator(ok, PREFS_A, CONFIRMED_A)
    assert state.result == ok and state.confirmed == CONFIRMED_A and fake.calls == []
    with pytest.raises(ValueError):
        svc.from_generator(
            PipelineResult(status="unavailable", error_kind="network"), PREFS_A, None
        )


def test_followup_confirmed_q3() -> None:
    merged = PlannerService.followup_confirmed(
        ConfirmedIngredientList(items=["eggs", "Rice"]), ["rice", "onions"]
    )
    assert merged is not None and merged.items == ["eggs", "Rice", "onions"]
    assert PlannerService.followup_confirmed(None, []) is None
    many = PlannerService.followup_confirmed(None, [f"item {i} x" for i in range(80)])
    assert many is not None and len(many.items) == 60


def test_shopping_list_uses_confirmed() -> None:
    sl = PlannerService.shopping_list(PLAN_A, CONFIRMED_A)
    assert {i.name for i in sl.already_have} == {"eggs", "cream", "tomatoes", "bok choy", "garlic"}
    assert [i.name for i in sl.to_buy] == ["oil"]


def test_slots_are_separate() -> None:
    state: dict[str, Any] = {}
    store = SessionStore(state)
    gen, planner = PlanSlot(store, "generator"), PlanSlot(store, "planner")
    ok = PipelineResult(status="ok", plan=PLAN_A, generation_calls=1)
    gen.push(ok)
    planner.add_explanation("0:0", "x")
    planner.set_followup_notice(FollowUpResult(kind="declined", text="no"))
    planner.push(ok)
    planner.append_turn(ChatTurn(role="user", text="hi"))
    assert store.current_result() == ok  # Generator keys unchanged (U5-D1)
    assert state["rc_planner_results"] == [ok]
    assert planner.explanations() == {} and planner.followup_notice() is None
    assert gen.conversation() == [] and len(planner.conversation()) == 1
    planner.set_pending_followup("again")
    planner.reset()
    assert planner.current_result() is None and planner.pending_followup() is None
    assert gen.current_result() == ok and gen.previous_result() is None


def test_planner_session_keys() -> None:
    store = SessionStore({})
    assert store.planner_marks() == set() and not store.planner_accepted()
    store.set_planner_marks({"rice"})
    store.set_planner_unmarked({"garlic"})
    store.set_planner_accepted(True)
    store.set_planner_from_generator(True)
    store.set_planner_description("tacos")
    store.set_planner_confirmed(CONFIRMED_A)
    assert store.planner_marks() == {"rice"} and store.planner_unmarked() == {"garlic"}
    assert store.planner_accepted() and store.planner_from_generator()
    assert store.planner_description() == "tacos" and store.planner_confirmed() == CONFIRMED_A


@given(planner_states())
def test_tp_u5_5_planner_state_round_trip(state: PlannerState) -> None:
    assert PlannerState.model_validate_json(state.model_dump_json()) == state


@given(shopping_lists())
def test_tp_u5_5_shopping_list_round_trip(sl: ShoppingList) -> None:
    assert ShoppingList.model_validate_json(sl.model_dump_json()) == sl
