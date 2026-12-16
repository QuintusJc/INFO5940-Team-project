# Step 4 - Propagation Register

**Date**: 2026-12-16
**Plan**: `construction/plans/step4-doc-propagation-plan.md` (approved; Q1 A, Q2 A, Q3 A, Q4 A)
**Status**: Rows R-1 to R-6 approved by the team at Checkpoint 1 (2026-12-16). **All rows applied in Part B (2026-12-16)**; Checkpoint 2 approved 2026-12-16.

## What was reviewed

| Unit | Files read | Decisions checked |
|---|---|---|
| U1 Foundation | 8 design files + code summary | U1-D1 to U1-D23 |
| U2 Receipt Intake | 8 design files + code summary | U2-D1 to U2-D16 |
| U3 Recipe Engine | 8 design files + code summary | U3-D1 to U3-D24 |
| U4 Follow-Up | 8 design files + code summary | U4-D1 to U4-D15 |
| U5 Planner | 8 design files + code summary | U5-D1 to U5-D13, BR-L4 known limitation |
| U1 Could slot (sample mode) | 8 design files + code summary | S-D1 to S-D8 |
| Application design | `application-design.md`, `components.md`, `component-methods.md`, `services.md`, `component-dependency.md`, `unit-of-work*.md` | against the unit designs and the repository |

**Method**: each decision was compared with the text of `requirements.md` and `stories.md`. Every file path named in a unit design or application design file was checked against the repository (read only). The only missing paths are `kitchen.py`, `tests/test_prototype.py` (deleted in U3, as designed; U3-D16) and the old `src/receiptchef/llm_client.py` path (D-6). All three appear only in historical records, except NFR-1.4 (row R-1).

---

## 1. Requirements and Stories Changes (need approval at Checkpoint 1)

Each change is marked **[S4]**, with the old text in ~~strikethrough~~ (Q1 A).

| Row | Source (design) | What the code does | `requirements.md` change | `stories.md` change |
|---|---|---|---|---|
| R-1 | D-6, C-28, U1 code | The single client module is `src/receiptchef/infra/llm_client.py`; sample mode uses `infra/sample_llm_client.py`, which implements the same `LLMClient` protocol. The Ollama backup was never built. | **NFR-1.4**: path becomes `src/receiptchef/infra/llm_client.py`; add "sample mode (FR-10.5) uses a second implementation of the same protocol that never calls the network"; Ollama noted as an untested backup option | None (no story names the module) |
| R-2 | U3-D7, U3-D8, U3-D21, BR-B6 | After 3 calls the pipeline ends in one of three ways: Plan B (only time, calorie, cuisine or dish-count problems remain); **no plan shown** when a dietary, unconfirmed-ingredient or impossible-calorie-estimate problem remains ("could not find a safe plan", or for non-dietary problems "We couldn't create a plan that passes our checks..."); a "Try again" error when no valid model output was received. | **FR-5.7**: state these three outcomes. Today FR-5.7 says only "presents the conflict explanation and Plan B" | None. US-PLB-03 Scenario 4 already describes the dietary case, and US-ERR-01 the "Try again" case. The non-dietary "no plan" message is an internal safety case that no story describes (U3-D21) |
| R-3 | U3-D4, U3-D22 | If a bundled data file is missing or invalid, or `dietary_terms.json` has no `reviewed_by`, the app shows "ReceiptChef could not load its data file `<name>` (<reason>)..." and does not continue | New **FR-10.6**: the message names the file and the reason; an unreviewed dietary term list is never used (R3-Q13 B) | None (a setup case for the team, like FR-10.4, which US-TRU-01 covers for the key only). Team may ask for a scenario in US-TRU-01 instead |
| R-4 | U2-D10, U2-D11, U2-D16 | `st.data_editor` cannot color rows. An unclear row shows "Needs review" in a status column, plus a warning line above the table with the raw text, best-guess name and explanation side by side. The row is resolved by the "OK" tick box, a "Looks right" button, a rename or a delete | **FR-3.2**: "visually highlighted" explained as above | **US-REV-01** Scenario 1: "visually highlighted" becomes "marked 'Needs review' and listed in a warning line above the table that shows..."; Scenario 3: add "ticks OK or clicks 'Looks right'" to the ways of resolving |
| R-5 | S-D4, S-D5 | Turning sample mode **on** also clears the current receipts, list, plans and conversation (dietary preferences stay). The flag lasts only for the browser session | **FR-10.5**: add both points | **US-TRU-04** Scenario 2: add "any current list and plan are cleared first; dietary preferences stay"; Scenario 6: add "sample mode is off again after a restart" |
| R-6 | `aidlc-state.md` | Revision 3 was approved 2026-12-14 | Header still says "Revision 3 for team review"; change to "approved 2026-12-14"; add the **[S4]** revision note and a new **Section 11 [S4] change summary** | Header: add the [S4] revision line; the active story count stays **34** (no story added or cut) |

**Checked, no requirements or stories change** (reason in brief):

| Source | Reason |
|---|---|
| U1-D1 to D19, D22 | Internal model, session and logging structure; no behavior the requirements describe changes |
| U1-D8 (effort `low`), U1-D20 (`RECEIPTCHEF_DOTENV_PATH`), U1-D21 (`beta.messages.create` + `transform_schema`), U1-D23 (SDK log cap) | Technology details: go to `technical-environment.md` (B6). U1-D23 enforces NFR-2.6 as written |
| U2-D1 to D9, D12 to D15 | Implement FR-2 and FR-3 as written; U2-D3 (payment lines never requested) satisfies FR-2.5 and FR-2.9 |
| U3-D1 to D6, D9 to D20, D22 to D24 | Internal signatures, matching rules or data loading; U3-D3 and U3-D4 make existing rules stricter |
| U4-D1 to D15 | Additive contract fields and placement (U4-D11 builds a story scenario in U5; the text is unchanged) |
| U5-D1 to D13 | Implement FR-9 and US-PLN-01 to 04 as written; U5-D11 is FR-9.7's own wording; U5-D13 is display only |
| BR-L4 store-hint limitation | Team decision 2026-12-15: a known limitation in the design, no requirement change (FR-9.6 asks only for an "approximate" unit) |
| S-D1 to S-D3, S-D6 to S-D8 | Implement FR-10.5 and US-TRU-04 as written |
| NFR-5.5, NFR-5.7, stories QC-8 | Already updated at Build and Test |
| NFR-1.1 Python 3.12+, NFR-1.3 model | Still true (`requires-python >=3.12`, default `claude-sonnet-5-5`) |
| Manual click-through not run | An open test task (`build-and-test-summary.md`), not a requirement change |

---

## 2. Application Design Changes (B2; no requirements impact)

| Row | File | Change |
|---|---|---|
| AD-1 | `application-design.md` (consolidated) | Section 10 lacks the **[U4]**, **[U5]** and **[U1 Could]** refinement rows that `component-methods.md` Section 10 has (15 rows); copy them so both documents match |
| AD-2 | `components.md`, `application-design.md` package tree | Add files the code has: `ui/navigation.py`, `ui/plan_slot.py`, `ui/session_reset.py`, `ui/widgets/banner.py`, `dietary_form.py`, `followup_section.py`; `services/registry.py`; `domain/requests.py`, `domain/followup.py`; `assets/bag.webp` sits in `assets/`, not in `assets/ingredients/`; add `.streamlit/config.toml` (theme) |
| AD-3 | `unit-of-work.md` Section 3 test tree, `unit-of-work-dependency.md` (U3 tests line) | Tests are flat `tests/test_uN_*.py` files; integration checkpoints are in `tests/` (U2-D13, U3-D15, `integration-test-instructions.md`); there are no unit folders and no `tests/integration/` |
| AD-4 | `unit-of-work.md` (U2 prerequisite, Section 7 table), `unit-of-work-dependency.md` (fixtures row) | Receipt fixture wording ("prototype sample", "blurred") marked superseded by NFR-5.5 [B&T]: 3 Wegmans receipts, store-masked card numbers |
| AD-5 | `unit-of-work.md` U3 prototype clean-up | Mark done (U3 Gate 2, commit `4e51005`) |

## 3. Unit Design Files (B1)

| Row | File | Change |
|---|---|---|
| UD-1 | `u1-foundation/nfr-design/logical-components.md` | "Keep until U3: `kitchen.py`, `tests/test_prototype.py`": add "(deleted in U3, U3-D16)" |
| - | All other unit design files | No stale names found; decisions are already recorded in each `business-rules.md`. Historical mentions of `kitchen.py` stay as records |

## 4. vision.md (B5; team input document, Q4 A)

| Row | Section | Change |
|---|---|---|
| V-1 | 1 | Model `claude-sonnet-5-5` (changeable with `RECEIPTCHEF_MODEL`); local Streamlit app; one line on the prototype (built before Construction, kept on `prototype/reference-snapshot`, replaced by the new app; dish-photo mode and dish-image prompt not in the app) |
| V-2 | 2.2 | Keep the photo-cut note; mention that "Looks right" / OK resolves unclear rows (R-4) only if the team approves R-4 |
| V-3 | new 2.8 | **Sample mode (Could, built)**: demo of the receipt-to-recipe flow on a saved Wegmans receipt with recorded responses; no API key or network; labeled "Sample - saved example data"; dietary checks still apply |
| V-4 | new 2.9 or note | **Ingredient icons (Could, built)**: static pixel-art icons by Hefeng Zhang next to recipe ingredients and shopping-list lines; decorative, names always shown as text; the app never generates images |
| V-5 | 3 | "Generated images of recipes or dishes" becomes "Generated images of any kind (static bundled icons only)"; add "Dish-photo mode from the early prototype" |
| V-6 | 4 | Keep each open question; add its answer and requirement: receipt formats -> Wegmans for the MVP (NFR-5.5); unfamiliar items -> "Needs review" plus explanation (FR-3.2); amounts -> no "amount available" input, recipes state amounts (FR-3.4, FR-3.5); preferences -> local file until "Clear preferences" (FR-1.4, FR-1.6); receipt images -> memory only, discarded at session end (FR-2.10) |

## 5. technical-environment.md (B6; team input document, Q3 A)

| Row | Topic | Change |
|---|---|---|
| T-1 | Versions | Python 3.12+ (minimum in `pyproject.toml`; the team environment runs Python 3.14.2; ruff target py312); uv 0.13.13 with `uv.lock`; `anthropic` 0.125.0 (`>=0.125,<1`); `streamlit` 1.68.0 (`>=1.68,<2`); Pydantic v2, Pillow, python-dotenv; dev: pytest, pytest-cov, Hypothesis, mypy (strict, pydantic plugin), ruff |
| T-2 | Claude | Default `claude-sonnet-5-5` (`infra/config.py`); settings `RECEIPTCHEF_MODEL`, `RECEIPTCHEF_EFFORT` (default `low`, U1-D8), `RECEIPTCHEF_DOTENV_PATH`, `RECEIPTCHEF_PREFERENCES_PATH`, `RECEIPTCHEF_LOG_LEVEL`; calls use `client.beta.messages.create` with `anthropic.transform_schema` and Pydantic validation by the app (U1-D21); `anthropic` / `httpx` / `httpcore` logs capped at WARNING (U1-D23); server-side refusal fallback (NFR-1.3) |
| T-3 | C-23 to C-27 | Apply in final form (sample client; no image generation but static icons allowed; 3 Wegmans receipt fixtures; AI-drafted, team-reviewed `dietary_terms.json` and `reference_recipes.json`; `data/sample/journey_a.json`; `assets/`; photo-cut scope wording); mark them applied in `technical-environment-proposed-changes.md` |
| T-4 | Layout | Package tree as in AD-2; tests flat with `test_uN_` prefixes (AD-3); `.streamlit/config.toml` theme |
| T-5 | Testing | Receipt fixtures: 3 Wegmans receipts with reviewed expected files; live tests: `-m live` (excluded by default); calorie spot check `scripts/check_calories.py` **deferred** (NFR-5.7); coverage result 99% |
| T-6 | Single client module | Ollama backup: an untested option, not built |
| T-7 | Example code | `apply_totals` and the page handler match the code; the test example calls `check_plan(plan, prefs, ...)`, but the real signature is `check_plan(plan, request, terms, other_restriction_conflicts=[])` (U3-D19): fix the call |
| T-8 | Credits | Ingredient icons by Hefeng Zhang next to the `assets/` entry |

## 6. README.md (B7, Q2 A)

| Row | Change |
|---|---|
| RM-1 | "Early prototype" sentence: past tense. Its image preparation, review-table layout, grocery-list layout and ingredient icons **were** adapted into the app; the rest was rebuilt through AI-DLC; dish-photo mode and dish-image prompt were dropped |

## 7. Consistency Sweep Targets (B8)

Ingredient photos described as in scope; `tests/u1_foundation/`-style folders; `tests/integration/`; `scripts/check_calories.py` described as active; "being adapted"; "5-10 receipts"; "blurred" fixtures.
