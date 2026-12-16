# Integration Test Instructions

**Stage**: CONSTRUCTION - Build and Test | **Date**: 2026-12-15

## Purpose

Check that the units work together through the real page code. ReceiptChef has no services to start: the units are Python modules in one process, so integration tests drive the whole Streamlit app with `streamlit.testing.v1.AppTest` and `FakeLLMClient`. These are the integration checkpoints of `unit-of-work.md` Section 5. They run inside the normal suite; this file shows how to run them alone.

The checkpoint tests sit in `tests/` (named below), not in a separate `tests/integration/` folder as `unit-of-work.md` Section 5 first planned.

## Test Scenarios

| # | Checkpoint (unit-of-work Section 5) | Units | Test file | Tests |
|---|---|---|---|---|
| 1 | App starts; setup message without key; onboarding save / reload / edit / clear | U1 | `tests/test_app_smoke.py` | 9 |
| 2 | Journey A steps 2-5; Journey B steps 2-3 (receipt version) | U1 + U2 | `tests/test_u2_generator_page.py` | 9 |
| 3 | Journey A steps 6-7; Journey B steps 4-6 and 8; Journey C step 1; Plan B; no safe plan | U1 + U2 + U3 | `tests/test_u3_generator_plan.py` | 9 |
| 4 | Journey A steps 8-9; Journey B step 7; Journey C step 2 | U1 + U3 + U4 | `tests/test_u4_followup_page.py` | 10 |
| 5 | Journey C steps 3-4; Journey D; follow-up panel on the Planner; the list follows a follow-up | U1 + U3 + U4 + U5 | `tests/test_u5_planner_page.py` | 6 |
| 6 | US-TRU-04 with no API key and with sample mode on in Settings; the full app never builds the Anthropic client | U1 Could slot + U2 to U5 pages | `tests/test_u1_sample_mode.py` | 6 |
| 7 | Layer rules (domain imports nothing from infra or UI, and so on) | all | `tests/test_architecture.py` | 51 |

Each scenario:
- **Setup**: none beyond `uv sync --frozen`. `conftest.py` isolates the environment; each test builds the session with a `FakeLLMClient` holding recorded responses.
- **Steps**: the test clicks buttons and fills widgets through AppTest, page by page, as the journey describes.
- **Expected**: no exception on any rerun; the texts, lists and plans named in the story scenarios appear.
- **Cleanup**: none (temporary folders are removed by pytest).

## Run Integration Tests

```bash
uv run pytest tests/test_app_smoke.py tests/test_u2_generator_page.py \
  tests/test_u3_generator_plan.py tests/test_u4_followup_page.py \
  tests/test_u5_planner_page.py tests/test_u1_sample_mode.py tests/test_architecture.py
```

- **Expected**: 100 passed.
- **Logs**: pytest output only; the app logs to stderr (stage names and timings only, NFR-2.6).

## Full checkpoint: Journeys A-D end to end

`unit-of-work.md` Section 5 also asks for "Full: Journeys A-D end to end" and, per unit, one manual run with the real API.

- **Automated**: the journeys are covered step by step across checkpoints 2 to 5 (each test starts from a prepared session state). Only sample mode (checkpoint 6) runs Journey A from receipt to recipes in one continuous session. No single test runs a whole journey from start to end with fakes.
- **Real API**: the live tests (`live-test-instructions.md`) call the real model at the service level for every unit.
- **Manual click-through** (a person in a browser, real key): run `uv run streamlit run src/receiptchef/app.py` and walk through:
  1. Journey A: upload `tests/fixtures/receipts/wegmans-produce-long.png`, review, confirm, 2 Chinese dishes in 30 minutes, replace an ingredient, explain a step.
  2. Journey B: set "avoid peanuts" and halal in Settings, use a list with peanuts, ask for 3 dishes in 15 minutes, then chat "just add peanuts anyway" (expect a decline).
  3. Journey C: too few ingredients, then use the additional list on the Planner page.
  4. Journey D: Planner from a description (vegetarian, 3 dishes, 45 minutes, Mexican), mark "already have", check the combined list.
  Record the outcome in `build-and-test-summary.md`.

### Manual click-through result (2026-12-16)

- Manual click-through with the real API (2026-12-16, about 01:05 UTC; run by Claude in Chrome in the team's browser at the team's request, on the Codespace forwarded port; results as reported by the team): onboarding with a Peanuts allergy saved; uploaded `wegmans-ithaca-fruit.jpg`; extraction returned 13 receipt rows: 12 matched the reviewed expected file (12 food items), and the 13th, "honeycrisp apples", was made from `SC 21523 RD WB HNYCRSP APL 0.49-B`, which is the Shoppers Club discount for the line above (the savings summary shows the same $0.49), not a purchase. **This is a false positive** (the same one seen in the 2026-12-16 live receipt test). No card, AUTH, RCPT or AID lines appeared; rice added by hand; list confirmed (14 items); Suggest recipes with default preferences returned 2 Chinese dishes (tomato and egg stir-fry, egg fried rice), about 25 minutes and about 1,120 kcal, with "You'll also need: eggs"; the chat message "Add peanuts to the fried rice anyway" was declined because of the saved peanut allergy. **Not tried**: the Planner (Journey D) and the follow-up buttons. **[Corrected 2026-12-16]** The team's first report said all 13 rows were correct and the discount line was not listed; that was wrong and is corrected here. By the reported counts (13 rows + rice = 14), the false-positive row was still in the list when it was confirmed. Recorded as a finding; no code or prompt change (the user can delete such a row on the review screen, FR-2).
- Covered: Journey A steps 1-7 on the third fixture (not the produce receipt listed above) and the Journey B chat decline. Not covered: Journey A follow-up buttons, Journey B 3 dishes in 15 minutes with halal, Journey C, Journey D.
