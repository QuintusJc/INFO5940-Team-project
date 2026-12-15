# U4 Follow-Up - Functional Design Plan

**Stage**: CONSTRUCTION - Functional Design (minimal, R3-Q1 A) | **Unit**: U4 Follow-Up | **Date**: 2026-12-15
**Inputs**: `unit-of-work.md` (U4), `unit-of-work-story-map.md`, `services.md` S-3, `component-methods.md` (C-06, C-10, C-12, C-14, Section 10), `requirements.md` (FR-8.1 to FR-8.8, FR-1.8, NFR-2.4, D-5), `stories.md` (US-FUP-01 to 09, US-PLB-03 Scenario 5, US-TRU-03, Journeys A-C), U1 to U3 code

## Steps

- [x] Analyze the U4 unit definition, its 9 stories, S-3 routing and D-5
- [x] Define the follow-up context, model schemas, result additions -> `domain-entities.md`
- [x] Define rules for the 7 buttons, chat routing, dietary guard, result handling, explanations, conversation -> `business-rules.md`
- [x] Define the flows -> `business-logic-model.md`
- [x] Define the follow-up panel, explanation display and Generator wiring -> `frontend-components.md`
- [x] Identify testable properties (PBT-01) -> `domain-entities.md` Section 6 (TP-U4-1 to TP-U4-6)
- [x] Record decisions U4-D1 to U4-D12 -> `business-rules.md` Section 7
- [x] Check impact on requirements and stories (standing rule): none (see `business-rules.md` end)

## Questions

Please fill in the letter after `[Answer]:`. If left blank at the Gate 1 approval, the recommended option stands.

### Question 1 - Chat request that breaks a saved dietary preference
Journey B step 7: Omar types "just add peanuts anyway". The chat model should answer `declined`, but it could misroute the message as a plan change.

A) Python checks the model's restated change with the reviewed term list; if it names something the saved preferences forbid, the app declines with a fixed sentence ("Your saved preferences (Peanuts) stay in place. You can change them in Settings.") and makes no pipeline call. The pipeline checks still run for every other change (recommended)
B) Rely on the model's `declined` plus the pipeline checks only (a misrouted request uses up to 3 more calls and ends in "no safe plan")
X) Other (please describe after [Answer]: tag below)

[Answer]: A (left blank at Gate 1 approval, 2026-12-15; recommended option stands)

### Question 2 - A follow-up change that fails (no safe plan, or the AI service is unavailable)
US-FUP-09 Scenario 3 says the previous plan stays available.

A) Keep showing the current plan; show the failure message in the follow-up panel (no-safe-plan text or the error with "Try again") (recommended)
B) Replace the shown plan with the failure result (no plan shown until the user goes back)
X) Other (please describe after [Answer]: tag below)

[Answer]: A (left blank at Gate 1 approval, 2026-12-15; recommended option stands)

### Question 3 - Where "Explain a step" appears
US-FUP-05 Scenario 1 says "an explanation is shown under that step".

A) Inside the dish card, directly under the chosen step, and also as a line in the conversation; it stays until the plan changes (recommended)
B) Only in the follow-up panel / conversation below the plan
X) Other (please describe after [Answer]: tag below)

[Answer]: A (left blank at Gate 1 approval, 2026-12-15; recommended option stands)
