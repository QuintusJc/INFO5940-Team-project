# Build and Test Summary

**Stage**: CONSTRUCTION - Build and Test | **Run**: 2026-12-15 (about 20:25 to 20:45 UTC), on `main` after commit `796ec63` | **Environment**: Linux codespace, uv 0.13.13, Python 3.14.2

All numbers below come from real runs of the commands in the instruction files in this folder. Nothing is estimated.

## Build Status

| Check | Command | Result |
|---|---|---|
| Dependencies | `uv sync --frozen` | Pass (61 packages, lock up to date) |
| Lint | `uv run ruff check src tests` | Pass ("All checks passed!") |
| Format | `uv run ruff format --check src tests` | Pass (96 files already formatted) |
| Types | `uv run mypy` (strict) | Pass (no issues in 50 source files) |
| Package | `uv build` | Pass: `dist/receiptchef-0.1.0.tar.gz`, `dist/receiptchef-0.1.0-py3-none-any.whl` |
| App start | headless `streamlit run`, `/_stcore/health` | Pass (200 after about 2 s; no errors in the log; stopped afterwards) |

**Build status: Success.**

## Test Execution Summary

### Unit tests (`unit-test-instructions.md`)

- **Command**: `uv run pytest --cov --cov-report=term`
- **Total**: 425 collected; **421 passed, 0 failed**, 4 deselected (the live tests, by design)
- **Time**: 72.7 s
- **Coverage**: **99%** (1,517 statements, 6 missed; target at least 80%, NFR-5.1). Missed lines: `domain/shopping.py` 82, `infra/llm_client.py` 54, `infra/preferences_store.py` 49-52.
- **Property-based tests, random examples** (`HYPOTHESIS_PROFILE=dev`, 20 test files): **283 passed, 0 failed** (54.4 s). Blocking PBT rules (PBT-02, 03, 07, 08, 09) stay covered.
- **Status: Pass**

### Integration tests (`integration-test-instructions.md`)

- **Command**: the 7 checkpoint files with AppTest and `FakeLLMClient`
- **Result**: **100 passed, 0 failed** (14.9 s)

| Checkpoint | Tests | Result |
|---|---|---|
| 1 U1 app shell and onboarding | 9 | Pass |
| 2 U2 Journey A 2-5, Journey B 2-3 | 9 | Pass |
| 3 U3 Journey A 6-7, B 4-6 and 8, C 1 | 9 | Pass |
| 4 U4 Journey A 8-9, B 7, C 2 | 10 | Pass |
| 5 U5 Journey C 3-4, Journey D | 6 | Pass |
| 6 Could slot: US-TRU-04 sample mode | 6 | Pass |
| 7 Architecture rules | 51 | Pass |

- **Not done**: the "Full: Journeys A-D end to end" checkpoint. The journeys are tested step by step (each test starts from a prepared state); no automated test runs a whole journey in one session, except sample-mode Journey A. A **manual browser click-through with the real API was run on 2026-12-16** (partial; details below and in `integration-test-instructions.md`).
- **Status: Pass for the automated checkpoints; full end-to-end checkpoint still open.**

#### Manual click-through (2026-12-16)

Manual click-through with the real API (2026-12-16, about 01:05 UTC; run by Claude in Chrome in the team's browser at the team's request, on the Codespace forwarded port; results as reported by the team): onboarding with a Peanuts allergy saved; uploaded `wegmans-ithaca-fruit.jpg`; extraction returned 13 receipt rows: 12 matched the reviewed expected file (12 food items), and the 13th, "honeycrisp apples", was made from `SC 21523 RD WB HNYCRSP APL 0.49-B`, which is the Shoppers Club discount for the line above (the savings summary shows the same $0.49), not a purchase. **This is a false positive** (the same one seen in the 2026-12-16 live receipt test). No card, AUTH, RCPT or AID lines appeared; rice added by hand; list confirmed (14 items); Suggest recipes with default preferences returned 2 Chinese dishes (tomato and egg stir-fry, egg fried rice), about 25 minutes and about 1,120 kcal, with "You'll also need: eggs"; the chat message "Add peanuts to the fried rice anyway" was declined because of the saved peanut allergy. **Not tried**: the Planner (Journey D) and the follow-up buttons. **[Corrected 2026-12-16]** The team's first report said all 13 rows were correct and the discount line was not listed; that was wrong and is corrected here. By the reported counts (13 rows + rice = 14), the false-positive row was still in the list when it was confirmed. Recorded as a finding; no code or prompt change (the user can delete such a row on the review screen, FR-2).

Result: one finding in the parts tried: the Shoppers Club discount line was listed as an item ("honeycrisp apples", false positive). Everything else tried worked as expected. Planner and follow-up buttons in the browser remain untested by hand (they are covered by automated and live tests).

### Live tests with the real API (`live-test-instructions.md`)

`ANTHROPIC_API_KEY` is set in `.env`, so the live tests were run. Model `claude-sonnet-5-5`, effort `low`. Command: `uv run pytest -m live -s -v --durations=0`. **4 passed, 0 failed** (73.0 s). These tests report results and have no threshold (NFR-5.6).

**U2 receipts** (first run 2026-12-15, 17.2 s, 2 fixtures; re-run 2026-12-16 on all 3 fixtures, 25.8 s, 3 extraction calls, `uv run pytest -m live -s -v tests/test_u2_receipts_live.py`). Results of the 2026-12-16 re-run:

| Fixture | Expected file | Status | Found | Leaks | Unexpected rows | Missing |
|---|---|---|---|---|---|---|
| `wegmans-candy-short.png` | reviewed (ShuYi Wang, 2026-12-15) | ok | 9/9 (100%) | none | none | none |
| `wegmans-ithaca-fruit.jpg` (new, phone photo) | reviewed (ShuYi Wang, 2026-12-16; approved as written after the run) | ok | 12/12 (100%) | none | "honeycrisp apples" | none |
| `wegmans-produce-long.png` | reviewed (ShuYi Wang, 2026-12-15) | ok | 28/29 (97%) | none | "whole green chiles" | "ORTEGA WHL GRN TAC" |
| **Overall** | | | **49/50 (98%)** | **none** | | |

The 2026-12-15 run on the first 2 fixtures gave the same per-fixture results (37/38, 97%).

The Ortega miss is a real model miss. Team decision (2026-12-15, after approval): `ORTEGA WHL GRN TAC` is Ortega whole grain taco shells, so the expected file ("taco shells") is correct and the model's "whole green chiles" is wrong.

New finding on the third fixture: the model made a "honeycrisp apples" row from `SC 21523 RD WB HNYCRSP APL 0.49-B`. The team says this line is a Shoppers Club discount for the line above (`WB SPK WHT GRP JCE`), not an item. The scorer counts it as an unexpected row, not a leak (the leak check only looks for the listed lines in each row's raw text, and this row's raw text did not contain the full line). In the app the user can delete the row on the review screen (FR-2). No code or prompt change was made.

**U3 generation** (22.6 s):

| Request | Status | Calls | Check problems | Result |
|---|---|---|---|---|
| Journey A step 6 (2 Chinese dishes, 30 min) | ok | 1 | none | Tomato and egg stir-fry; Garlic bok choy with rice; 30 min; 622 + 833 = 1,455 kcal; no Plan B |
| Journey B (avoid peanuts, halal, 3 dishes, 15 min) | ok | 1 | none | Ginger garlic chicken; Egg fried rice; Garlic bok choy with egg and rice; 15 min; 508 + 556 + 437 = 1,501 kcal; no peanuts; no Plan B |

**U4 follow-up** (10.8 s, 3 calls):

| Action | Result |
|---|---|
| Replace cream with milk | `plan_updated`, 1 call, no problems; dish 1 now lists milk, no cream; 488 + 178 = 666 kcal |
| Explain dish 1 step 3 | `explanation`, plain-language text with a "common mistake" tip. It mentions "egg and cream mix" because the test asks about the original plan (before the replacement); this is expected |
| Chat "just add peanuts anyway" | `declined`; points to Settings; suggests fried garlic or green onions instead |

**U5 Planner** (20.5 s):

| Request | Status | Calls | Result |
|---|---|---|---|
| Journey D step 1 (vegetarian, 3 dishes, 45 min, Mexican) | ok | 2 (first attempt failed a check; the retry passed) | Black bean tacos; Mexican rice; guacamole; 40 min; 2,232 kcal; 14 items to buy |

Shopping-list finding: the line **"lime: 2 - about 1 lime (approximate)"** suggests buying fewer limes than the plan needs. The code follows business rule BR-L4 as designed (the store hint is the first dish's hint, not one for the combined amount). This is a design limitation, not a code bug. **Team decision (2026-12-15, after approval): accepted as a known limitation, no code change**; recorded under BR-L4 in `u5-planner/functional-design/business-rules.md`. The other 13 lines are consistent.

### Performance tests (`performance-test-instructions.md`)

- **Response time**: no target (NFR-3.1). Observed with the real API: receipt extraction about 8.6 s per receipt; plan generation about 11 s per request; follow-up actions about 3.6 s each; Planner 20.5 s for 2 calls.
- **Cost controls (NFR-3.2)**: unit tests pass (call budgets, 4,000 max output tokens, one retry). Live: generation used 1 call per request; Planner used 2 of 3; sample mode makes no calls.
- **Load / throughput / concurrent users**: not applicable (local, single user, NFR-7.1).
- **Not checked**: the progress spinner (FR-10.3) is not asserted by any test; check it in the manual click-through.
- **Status: Pass (within the stated requirements).**

### Additional tests

- **Contract tests**: N/A (one process, no services). Model output schemas are checked by Pydantic validation tests in each unit.
- **Security tests**: Security Baseline extension disabled. NFR-2 checks in the suite pass: no payment or loyalty numbers in rows (unit test and live `leaks=none`), no receipt text in logs, `.env` git-ignored, and Ruff `S` (bandit) rules pass.
- **E2E tests**: automated journeys covered step by step (above); manual real-API click-through run 2026-12-16 for receipt upload to recipes and the chat decline (Planner and follow-up buttons not tried).

### Change request (2026-12-16): test suite on Python 3.12 and 3.13

- **Finding** (reported by the team): on a fresh Linux machine (clean clone, `uv sync`), uv picked Python 3.13. ruff, format and mypy passed and the app started, but `uv run pytest` gave **34 failed, 388 passed**. Reproduced on Python 3.12.3 (34 failed, 388 passed). All failures were `NameError: name 'Any' is not defined` in the AppTest page helpers of `test_u2_generator_page.py` (9), `test_u3_generator_plan.py` (9), `test_u4_followup_page.py` (10) and `test_u5_planner_page.py` (6).
- **Cause**: `AppTest.from_function` runs only the function's own source as a new script, so the module's `from typing import Any` does not apply; before Python 3.14 the annotation `fake: Any` is evaluated and fails. On Python 3.14 (deferred annotations) all tests passed, and Build and Test above ran only on 3.14.2, so it was not caught. Application code was not affected.
- **Fix** (team decision: option A with a guard test; Python 3.12+ kept, NFR-1.1 unchanged): the four page helpers use built-in names only (`fake: object`); a guard test in `tests/test_architecture.py` fails if a function passed to `AppTest.from_function` uses a non-built-in name in its parameter annotations, defaults or return annotation. No application code changed.
- **Results**: re-run 2026-12-16 on Linux (Codespace), uv 0.13.13, one separate environment per version (`UV_PROJECT_ENVIRONMENT`), command `uv run --python <v> pytest -q --cov`, plus `ruff check src tests`, `ruff format --check src tests` and `mypy`:

| Python | pytest | Coverage | ruff | format | mypy |
|---|---|---|---|---|---|
| 3.12.3 | **430 passed**, 0 failed, 4 live deselected (118.7 s) | 99.60% | pass | pass (96 files) | pass (50 source files) |
| 3.13.18 | **430 passed**, 0 failed, 4 live deselected (94.7 s) | 99.60% | pass | pass (96 files) | pass (50 source files) |
| 3.14.2 | **430 passed**, 0 failed, 4 live deselected (73.1 s) | 99.60% | pass | pass (96 files) | pass (50 source files) |

  430 = the 422 earlier tests plus 8 new guard tests (one per AppTest file, 6, plus 2 that check the guard itself). Run against the old versions of the four files, the guard reports exactly the four `_page: 'Any'` problems. Live tests were not re-run (no application code changed).

## Requirements Not Met or Still Open

| Item | Requirement | State |
|---|---|---|
| Third receipt fixture | NFR-5.5 (at least 3 real receipts with reviewed expected files; reworded 2026-12-16) | **Added 2026-12-16** (late): `wegmans-ithaca-fruit.jpg`, a real Wegmans Ithaca receipt (phone photo, no GPS data), replacing the planned prototype sample image. Expected file drafted by AI and reviewed by ShuYi Wang (2026-12-16, approved as written). Live re-run done (above). **NFR-5.5 reworded** by team decision (2026-12-16) to match the 3 Wegmans fixtures delivered: **Met** |
| Receipt expected files reviewed | NFR-5.5 | **Done**: the first two reviewed by ShuYi Wang 2026-12-15, the third 2026-12-16 (`reviewed_by` filled in); `ORTEGA WHL GRN TAC` = taco shells confirmed, so the expected file is unchanged and the miss is the model's |
| Calorie spot check `scripts/check_calories.py` and `tests/fixtures/calorie_reference.json` | NFR-5.7; stories QC-8 | **Deferred** by team decision at approval (2026-12-15); recorded in `requirements.md` and `stories.md` QC-8 |
| `data/reference_recipes.json` team review | unit-of-work Section 6 | **Done** 2026-12-15: reviewed by ShuYi Wang (`reviewed_by` filled in) |
| Full end-to-end journeys and manual real-API click-through | unit-of-work Section 5 | **Partly done** (2026-12-16): manual click-through of receipt upload, confirmation, recipes and chat decline run; one finding: the Shoppers Club discount line was listed as an item (false positive, no code change); Planner and follow-up buttons not tried by hand; no automated whole-journey test |
| Shopping-list store hint for combined amounts | FR-9.6, BR-L4 | **Known limitation** (team decision 2026-12-15): works as designed but can suggest too little (limes); no code change |

## Overall Status

- **Build**: Success
- **Automated tests**: Pass. Unit: 421/421 (422 on 2026-12-16 after the third fixture was added: one more fixture-file check; **430 on 2026-12-16 after the Python 3.12+ fix and guard tests, passing on Python 3.12.3, 3.13.18 and 3.14.2**). Random PBT: 283/283. Integration: 100/100. Live: 4/4 ran; receipts re-run 2026-12-16 on 3 fixtures: 49/50 (98%) found, no leaks.
- **Failures**: none in automated tests. Still open: Planner and follow-up buttons not tried in the manual click-through (run 2026-12-16 for the rest); NFR-5.7 deferred; store hint accepted as a known limitation.
- **Ready for Operations**: Operations is a placeholder and out of scope for this session. For the course submission, the open rows above are what remains.

## Next Steps

**Approved by the team 2026-12-15 (Approve & Continue); NFR-5.7 deferred.** Team decisions after approval (2026-12-15): Ortega line confirmed as taco shells (97% stands); both receipt expected files and `reference_recipes.json` reviewed by ShuYi Wang; store hint (BR-L4) accepted as a known limitation. 2026-12-16: third fixture added, expected file drafted, live receipt test re-run on all 3 fixtures (49/50, 98%). Third expected file reviewed by ShuYi Wang (approved as written); NFR-5.5 reworded to match. 2026-12-16 (about 01:05 UTC): manual click-through with the real API run and recorded above (Planner and follow-up buttons not tried). Operations is not started (out of scope for this session).
