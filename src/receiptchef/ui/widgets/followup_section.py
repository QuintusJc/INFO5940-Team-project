"""Follow-up section (C-06, U5-D2): U4's Generator section 6, shared by the Generator and the
Planner. U4 design: business-logic-model.md Section 3, BR-R1 to BR-R5, U4-D9, U4-D10, U4-D15.
U5: BR-F1p to BR-F3p (Planner slot, confirmed list plus marks, no handoff button there).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Literal

import streamlit as st

from receiptchef.domain.followup import CHAT_TURNS_SENT, FollowUpContext, new_preferences
from receiptchef.domain.models import (
    ChatTurn,
    ConfirmedIngredientList,
    DietaryPreferences,
    FollowUpAction,
)
from receiptchef.domain.results import FollowUpResult, PipelineResult
from receiptchef.services.registry import Services
from receiptchef.ui.plan_slot import PlanSlot
from receiptchef.ui.widgets import followup_panel, notices, plan_view

FIRST_CALL = "Creating your plan..."
UPDATING = "Updating your plan..."
EXPLAINING = "Explaining the step..."
THINKING = "Thinking about your question..."
NOT_CHANGED = "I couldn't make that change safely, so your plan is unchanged."
UPDATED = "I updated your plan."


def progress_label(call: int, total: int) -> str:
    return FIRST_CALL if call == 1 else f"Checking and improving the plan (try {call} of {total})"


class Section:
    """Everything the section needs from its page."""

    def __init__(
        self,
        slot: PlanSlot,
        services: Services,
        dietary: DietaryPreferences | None,
        confirmed: ConfirmedIngredientList | None,
        description: str | None = None,
        source: Literal["generator", "planner"] = "generator",
        key_prefix: str = "fup",
        handoff: Callable[[], None] | None = None,
        sample_mode: bool = False,
    ) -> None:
        self.slot = slot
        self.services = services
        self.dietary = dietary
        self.confirmed = confirmed
        self.description = description
        self.source: Literal["generator", "planner"] = source
        self.p = key_prefix
        self.handoff = handoff
        self.sample_mode = sample_mode

    def context(self, result: PipelineResult) -> FollowUpContext | None:
        prefs = self.slot.recipe_preferences()
        if result.plan is None or prefs is None:
            return None
        return FollowUpContext(
            plan=result.plan,
            confirmed=self.confirmed,
            description=self.description,
            preferences=prefs,
            dietary=self.dietary or DietaryPreferences(onboarding_state="none"),
            conversation=self.slot.conversation()[-CHAT_TURNS_SENT:],
            source=self.source,
        )

    def _say(self, text: str) -> None:
        self.slot.append_turn(ChatTurn(role="assistant", text=text))

    def run(self, context: FollowUpContext, request: FollowUpAction | str) -> None:
        """Business logic model Section 3 (BR-R1, BR-R2, BR-R4)."""
        slot = self.slot
        slot.set_pending_followup(request)
        slot.set_followup_notice(None)
        label = THINKING if isinstance(request, str) else UPDATING
        if isinstance(request, FollowUpAction) and request.kind == "explain_step":
            label = EXPLAINING
        if isinstance(request, str):
            slot.append_turn(ChatTurn(role="user", text=request))
        with st.status(label) as status:

            def on_progress(call: int, total: int) -> None:
                status.update(label=progress_label(call, total))

            followup = self.services.followup
            if isinstance(request, str):
                result = followup.handle_chat(request, context, on_progress=on_progress)
            else:
                result = followup.handle_action(request, context, on_progress=on_progress)
            status.update(label="Finished", state="complete")
        self.apply(context, request, result)
        st.rerun()

    def apply(
        self, context: FollowUpContext, request: FollowUpAction | str, result: FollowUpResult
    ) -> None:
        slot = self.slot
        is_chat = isinstance(request, str)
        failed = result.kind == "unavailable" or (
            result.pipeline is not None and result.pipeline.status == "unavailable"
        )
        if not failed:  # keep the request for "Try again" (BR-R4)
            slot.set_pending_followup(None)
        if result.kind == "plan_updated" and result.pipeline is not None:
            if result.pipeline.plan is not None:  # BR-R1
                slot.push(result.pipeline)
                if isinstance(request, FollowUpAction):
                    slot.set_recipe_preferences(new_preferences(request, context.preferences))
                if is_chat:
                    self._say(result.text or UPDATED)
            else:  # Q2 A: keep the current plan
                slot.set_followup_notice(result)
                if is_chat:
                    self._say(NOT_CHANGED)
            return
        if result.kind == "explanation" and isinstance(request, FollowUpAction):  # BR-R2
            dish, step = request.dish_index or 0, request.step_index or 0
            slot.add_explanation(plan_view.explanation_key(dish, step), result.text or "")
            self._say(f"Dish {dish + 1} - Step {step + 1}: {result.text}")
            return
        if is_chat and result.kind in {"answer", "declined"}:
            self._say(result.text or "")
            return
        slot.set_followup_notice(result)

    def _additional(self, notice: FollowUpResult) -> None:
        lines = []
        for d in notice.additional:
            parts = []
            if d.to_buy:
                parts.append("You'll also need: " + ", ".join(i.name for i in d.to_buy))
            if d.pantry:
                parts.append(
                    "Assumed pantry items (please check): " + ", ".join(i.name for i in d.pantry)
                )
            text = "; ".join(parts) or "Nothing extra"
            lines.append(
                f"- **Dish {d.dish_index + 1}. {plan_view.md(d.dish_name)}** - {plan_view.md(text)}"
            )
        st.markdown("**What else you need**\n\n" + "\n".join(lines))
        if self.handoff is not None and st.button(  # US-FUP-07 Scenario 2
            "Make a shopping list", key="make_shopping_list_extra"
        ):
            self.handoff()

    def notice(self, context: FollowUpContext) -> None:
        notice = self.slot.followup_notice()
        if notice is None:
            return
        if notice.kind == "additional_list":  # BR-A7
            self._additional(notice)
            return
        if notice.kind == "declined":
            st.info(notice.text or "")
            return
        if notice.kind == "plan_updated" and notice.pipeline is not None:
            if notice.pipeline.status != "unavailable":  # no safe plan: plan kept (Q2 A)
                plan_view.render(notice.pipeline, self.dietary)
                st.caption("Your current plan above is unchanged.")
                return
            kind = notice.pipeline.error_kind
        else:
            kind = notice.error_kind
        pending = self.slot.pending_followup()
        if notices.model_error(kind, key=f"{self.p}_retry") and pending is not None:  # BR-R4
            self.run(context, pending)

    def render(self, title: str) -> None:
        current = self.slot.current_result()
        if current is None:
            return
        context = self.context(current)
        if context is None:  # BR-U1
            return
        st.subheader(title)
        self.notice(context)
        previous = self.slot.previous_result()
        can_go_back = previous is not None and previous.plan is not None
        request = followup_panel.render(
            context.plan,
            context.preferences,
            self.slot.conversation(),
            can_go_back,
            self.p,
            sample_mode=self.sample_mode,
        )
        if isinstance(request, followup_panel.GoBack) and previous is not None:  # BR-A5
            self.slot.push(previous)
            st.rerun()
        elif isinstance(request, followup_panel.ChatText):
            self.run(context, request.text)
        elif isinstance(request, FollowUpAction):
            self.run(context, request)
