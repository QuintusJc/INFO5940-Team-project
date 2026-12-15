# U4 Follow-Up - Business Logic Model

**Stage**: CONSTRUCTION - Functional Design (minimal) | **Unit**: U4 Follow-Up | **Date**: 2026-12-15
Rules: `business-rules.md`. Journeys: A steps 8-9, B step 7, C step 2 (`stories.md` Section 11).

## 1. `FollowUpService.handle_action(action, context) -> FollowUpResult`

```text
error = validate_action(action, context.plan)             -> declined(text=error), 0 calls (BR-A9)
identify_additional -> additional_list(additional_items(plan)), 0 calls (BR-A7)
explain_step        -> llm.text_json(explain_prompt(...), ExplanationSchema)
                       ok -> explanation(text); otherwise unavailable(error_kind)    (BR-A6)
change_dish_count, new < current
                    -> plan = drop_dishes(plan, indexes); prefs.dish_count = new
                       plan, est = apply_totals(plan); problems = est + check_plan(...)
                       -> plan_updated(PipelineResult ok / plan_b / no_safe_plan)    (BR-A3)
otherwise           -> request = PlanRequest(BR-A8 with change_text(action, plan))
                       plan_updated(pipeline.run(request))
log once (BR-R5)
```

## 2. `FollowUpService.handle_chat(text, context) -> FollowUpResult`

```text
reply = llm.text_json(chat_prompt(context, text), ChatReplySchema)
unavailable / invalid          -> unavailable(error_kind)
answer, or plan_change w/o change -> answer(text)                                   (U4-D7)
declined                       -> declined(text)
plan_change:
    conflicting_options(change, dietary.options, terms) -> declined(fixed sentence)  (BR-H4)
    otherwise -> plan_updated(text=reply.text, pipeline=pipeline.run(request with change))
log once (BR-R5)
```

## 3. Page Flow (Generator, below section 5)

1. Only when `current_result().plan` exists: section "6. Change or ask about your plan".
2. Panel returns a `FollowUpAction` or chat text -> `set_pending_followup(x)` -> service call inside a progress box.
3. Outcome: `plan_updated` with a plan -> push (explanations cleared), set recipe preferences if they changed (BR-A4, BR-A3); `explanation` -> `add_explanation` + conversation; `answer` / `declined` -> conversation; failures and the additional list -> `set_followup_notice`; rerun.
4. Notice shown in the panel until the next follow-up; "Try again" re-sends the pending request (BR-R4).
5. "Back to the previous plan" when `previous_result()` has a plan (BR-A5).
