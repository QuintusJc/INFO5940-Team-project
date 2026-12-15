# U1 Could Slot (Sample Mode) - Business Rules

**Stage**: CONSTRUCTION - Functional Design (minimal) | **Unit**: U1 Could slot - sample mode | **Date**: 2026-12-15
**Story**: US-TRU-04 (Could) | **Requirements**: FR-10.5, NFR-3.2, NFR-5.11, FR-1.8, A-10
**Questions**: Q1 in `aidlc-docs/construction/plans/u1-sample-mode-functional-design-plan.md`; rules that depend on it are marked **[Q1]**

## 1. Turning Sample Mode On and Off

| ID | Rule | Source |
|---|---|---|
| BR-S1 | Without an API key, the setup message offers "Try sample mode" (key `try_sample_mode`); no client is built and no model call is attempted | Scenario 1, US-TRU-01 |
| BR-S2 | Settings shows a "Sample mode" toggle (key `settings_sample_mode`) with the caption "Uses a saved example receipt and plan. No AI calls are made." | Scenario 2 |
| BR-S3 | Turning sample mode on or off clears the receipt images, extraction, rows, confirmed list, Generator plans, Planner state, explanations, notices and conversation (S-D4); dietary preferences stay | Scenario 6 |
| BR-S4 | Turning it off without an API key returns to the setup message | Scenario 6, BR-S1 |
| BR-S5 | Onboarding still runs first when no preferences are saved (dietary checks need them) | FR-1.8 |

## 2. Services in Sample Mode

| ID | Rule | Source |
|---|---|---|
| BR-S6 | The app builds the normal services with `SampleLLMClient` instead of the Anthropic client; the real extraction, pipeline, checks, follow-up and planner services run unchanged | D-14 |
| BR-S7 | Any request with no recording returns `unavailable("sample_mode")`, shown with the existing notice "This action needs the AI service and is not available in sample mode." and no "Try again" | Scenario 5 |

## 3. Generator in Sample Mode

| ID | Rule | Source |
|---|---|---|
| BR-S8 | Section 1 replaces the uploader with "Use the sample receipt" (key `sample_receipt_button`) and the caption "A saved Wegmans receipt with 13 items." The extraction call gets the placeholder image (S-D3); the file name shown is "sample receipt" | Scenario 2, D-14 |
| BR-S9 | Review and confirm work as normal (3 unclear lines to review) | FR-10.5 Journey A |
| BR-S10 | **[Q1]** The preference form stays usable; the caption "The sample plan has 2 Chinese dishes in about 30 minutes." is shown; other choices give Plan B with the differences listed | Q1 A |
| BR-S11 | Dietary preferences apply: the recorded plan goes through the normal checks; if it conflicts, the pipeline (which gets the same recording each call) ends with no safe plan and the page says "The sample plan does not fit your saved preferences, so it is not shown." instead of the usual no-safe-plan text | Scenario 4, A-10 |

## 4. Disabled Actions (Scenario 5)

| ID | Rule |
|---|---|
| BR-S12 | Follow-up panel (Generator and Planner): every button except "What else do I need to buy?" is disabled, and the chat box and send button are disabled; caption "In sample mode only "What else do I need to buy?" and "Make a shopping list" work." "Back to the previous plan" stays |
| BR-S13 | Planner: the description box and "Suggest dishes" are disabled with the caption "Describing a meal needs the AI service. Use Make a shopping list on the Generator page." "Make a shopping list", marks and the shopping list work |

## 5. Labels and Logging

| ID | Rule |
|---|---|
| BR-S14 | Every page shows the label "Sample - saved example data" under the banner while sample mode is on (Scenario 3) |
| BR-S15 | The app logs `event stage=app step=sample_mode on|off`; no receipt or plan text |

## 6. Design Decisions

| ID | Decision | Reason |
|---|---|---|
| S-D1 | Recordings are keyed `"ReceiptExtractionSchema"` and `"GenerationSchema"` (the design text said `"MealPlan"`) | The pipeline asks for `GenerationSchema`; Python computes totals and labels (U3-D2) |
| S-D2 | Every call for a recorded schema returns the same recording; revision calls are therefore free and bounded by the pipeline's 3-call limit | Keeps the real pipeline unchanged; Scenario 4 falls out of the normal checks |
| S-D3 | The placeholder image is the bundled bag icon | D-14 asks for a small bundled placeholder; no new binary file |
| S-D4 | Turning sample mode on also clears the session (not only turning it off) | Real and sample data never mix |
| S-D5 | The flag is session-only (not saved to disk) | A restart returns to the normal flow; nothing new written (NFR-2.2) |
| S-D6 | Disabled controls are disabled widgets with one caption, not hidden | Scenario 5 "disabled with a short explanation" |
| S-D7 | The sample-mode services are cached separately from the real ones (`st.cache_resource` keyed by mode) | Switching back never reuses the sample client |
| S-D8 | **[Q1]** No locked preferences | Real behavior, smaller change |

**Requirements and stories impact (standing rule)**: none. S-D1 corrects a key name in `application-design.md` (to be noted in `component-methods.md` at Code Generation); behavior follows FR-10.5 and US-TRU-04 as written.
