# U4 Follow-Up - Frontend Components

**Stage**: CONSTRUCTION - Functional Design (minimal) | **Unit**: U4 Follow-Up | **Date**: 2026-12-15

## 1. Generator Page Section Added by U4

```text
Generator page (ui/pages/generator.py)
+-- 1-3 upload / review / confirm (U2)
+-- 4-5 preferences and plan (U3); plan_view now receives the step explanations
+-- 6. Change or ask about your plan  (only when the current result has a plan)
    +-- followup_panel (ui/widgets/followup_panel.py)
        +-- 7 buttons                 keys: fup_replace, fup_different, fup_count, fup_adjust,
        |                                   fup_explain, fup_other, fup_additional
        +-- inputs for the open action keys: fup_dish, fup_ingredient, fup_replacement,
        |                                   fup_new_count, fup_drop, fup_minutes, fup_calories,
        |                                   fup_step, fup_send
        +-- notice (additional list, decline, failure + "Try again" key fup_retry)
        +-- "Back to the previous plan"      key: fup_previous
        +-- conversation (st.chat_message per turn)
        +-- chat text area (max 500, counter) + "Send" key: fup_chat_input, fup_chat_send
```

## 2. `followup_panel.render(plan, conversation, notice, can_go_back) -> PanelInput | None`

`PanelInput` is a `FollowUpAction`, a chat string, or a "back" request. The open action is kept in UI state (`rc_ui_fup_open`). Dish choices are shown as "1. Tomato and egg stir-fry"; steps as "Dish 1 - Step 3"; ingredients of the chosen dish by name. Time and calorie options reuse `preference_form` labels.

## 3. Display Rules

| Situation | Text |
|---|---|
| Progress (plan change) | "Updating your plan..." then the U3 labels per call |
| Progress (explain / chat) | "Explaining the step..." / "Thinking about your question..." |
| Explanation under a step | info box: "Explanation: ..." |
| Additional list | "**Dish 1. Name** - You'll also need: ...; Assumed pantry items (please check): ..." or "Nothing extra" |
| Dietary decline | "Your saved preferences (Peanuts) stay in place, so I can't add that. You can change them in Settings." |
| Failed change | U3 no-safe-plan text, or `notices.model_error` with "Try again" |

## 4. Tests

`AppTest` with `FakeLLMClient`, hand-made data and a confirmed list and plan in session: Journey A steps 8-9 (replace cream with milk; explain a step shows under the step), Journey B step 7 (chat "just add peanuts anyway" declined, no pipeline call, plan unchanged), Journey C step 2 (additional list, no call), fewer dishes (no call), other meals + back, unavailable + Try again, chat over 500 characters blocked.
