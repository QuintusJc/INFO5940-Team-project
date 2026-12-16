# ReceiptChef - Units of Work

**Stage**: INCEPTION - Units Generation (Part 2)
**Approved plan**: `aidlc-docs/inception/plans/unit-of-work-plan.md` (Q1 A, Q2 A, Q3 A -> Follow-Up 1 B, Q4 A, Q5 C -> Follow-Up 2 A, Q6 A, Q7 A)
**Related**: `unit-of-work-dependency.md`, `unit-of-work-story-map.md`, `components.md`
**[R2] Revision 2 (2026-12-05)**: ingredient-photo recognition (CR-Q17 A: U2 renamed Ingredient Intake and owns photos; CR-Q18 A + CR-CQ4 A: schedule re-planned, photo work is Should and cut first; CR-Q19 + CR-CQ2: owners recorded; CR-CQ1: 6 photo fixtures). Changed text marked **[R2]**.
**[R3] Revision 3 (2026-12-14)**: photo part of U2 cut (team decision 1); U2 renamed back to **Receipt Intake** (R3-Q6 A); prototype is reference only with a per-unit adoption list (team decision 2, D-15); Could items placed (icons in U3 / U5, sample mode in a U1 Could slot); dietary-terms rule changed (R3-Q13 B); receipt fixtures reduced (R3-Q12 B); Construction re-planned to 2026-12-16 11:59 PM ET with 2 gates per unit (R3-Q1 to R3-Q4). Changed text marked **[R3]**.

ReceiptChef is **one deployable application** (a local Streamlit app). The five units below are **modules** inside it, used to divide, order, and review Construction work. Each unit goes through Functional Design, NFR Requirements, NFR Design, and Code Generation in Construction; Build and Test runs once after all units. **[R3]** All units are driven from one session in build order (R3-Q2 A); Shuyi approves every gate (R3-Q3 A). Each unit has **2 gates**: Gate 1 approves the minimal-depth Functional Design, NFR Requirements, NFR Design, and the Code Generation plan together; Gate 2 approves the generated code (R3-Q1 A).

---

## 1. Unit Summary

| Unit | Purpose | Stories | Owner(s) | Build order |
|---|---|---|---|---|
| U1 Foundation | Shared models, LLM client, config, preferences, session, app shell, onboarding; **[R3]** sample mode (Could slot, last) | **[R3]** 6 (5 Must + 1 Could) | Shuyi | 1 (Could slot after U5) |
| U2 Receipt Intake **[R3]** (R2 name Ingredient Intake dropped) | Receipt images to a confirmed ingredient list | **[R3]** 7 | Rita | 2 |
| U3 Recipe Engine | Preferences, pipeline, checks, results, Plan B; **[R3]** ingredient icons (Could) | 8 | uki | 3 |
| U4 Follow-Up | Action buttons and chat | 9 | quintus | **[R3]** 4 |
| U5 Planner | Planner flow and shopping list; **[R3]** icons on the list (Could) | 4 | zhigu | **[R3]** 5 |
| **Total** | | **[R3] 34 active** (2 cut) | | |

**[R3]** Build order is sequential because one session drives all units (R3-Q2 A); "parallel" notes from Revision 2 no longer apply to scheduling, but the integration-only dependencies still let each unit be tested with fakes.

**Ownership** **[R2]** (CR-Q19 A / CR-CQ2 A): owners as written by the team in `photo-recognition-clarification-questions.md` on 2026-12-05. Names are recorded exactly as given; the team may correct spellings (for example, whether "zhigu" means Zhiqu from the README team table).

---

## 2. Unit Definitions

### U1 Foundation

- **Purpose**: Everything other units build on: the shared contracts, the only LLM client, configuration, preferences, session state, and the app shell.
- **Components**: C-01 app shell; C-02 onboarding page; C-05 settings page; C-06 `notices.py` widget; C-07 SessionStore; C-13 models (initial set); C-14 results (initial set); C-21 config; C-22 LLM client (`LLMClient` protocol and `AnthropicLLMClient`); C-24 preferences store; C-25 data loader (generic load-and-validate helper and path handling); C-26 logging; T-01 `FakeLLMClient`; T-02 Hypothesis strategies (initial set)
- **Responsibilities**:
  - Define the shared contracts: `models.py`, `results.py`, `LLMClient` protocol (Q4 A)
  - Call the Anthropic API with one automatic retry and the 4,000-token cap; return `LLMResponse` results
  - Load settings; show the setup message when the API key is missing
  - Save, load, and clear `.receiptchef/preferences.json`; add `.receiptchef/` to `.gitignore`
  - Register pages with `st.navigation`; route first launch to onboarding
  - Provide safe logging and the standard notices
  - Project setup: `pyproject.toml`, `uv.lock`, ruff, mypy, pytest, pytest-cov, Hypothesis, `.env.example`
- **Provides to other units**: models and results, `LLMClient` and `FakeLLMClient`, SessionStore, PreferencesStore, `log_event`, notices, data loading helper, base Hypothesis strategies
- **Uses**: nothing from other units
- **Definition of done**: app starts; setup message shown without a key; onboarding saves, reloads, edits, and clears preferences; `FakeLLMClient` and retry behavior tested; PBT round-trip for preferences JSON and model serialization; integration checkpoint 1 passes (Section 5)
- **[R3] Prototype handling in U1 Code Generation** (D-15, R3-Q9 A): restore `src/receiptchef/assets/` from snapshot `e797206` (13 new icons, catalog, banner files); delete the 13 superseded `.png` icons from `1c84544`; replace the prototype `app.py` with the app shell (banner adapted, tagline without "dish photo"); delete `prompts/dish-pixel-art.md` and the prototype screenshots that show the dish-photo mode; extend the prototype `pyproject.toml` to the approved tool set. `kitchen.py` and `tests/test_prototype.py` stay until U3 (their remaining parts are adapted by U2 and U3).
- **[R3] U1 Could slot - sample mode (US-TRU-04, FR-10.5)**, run after U5 with its own 2 gates: C-28 `SampleLLMClient`, `load_sample_responses`, `data/sample/journey_a.json` (prototype `SAMPLE_RECEIPT` and `RECEIPT_RECIPE` converted to the approved schemas, D-14), setup-message offer, Settings toggle, SessionStore flag, sample banner, and disabling model-only actions in U4's panel and the Planner request (new sections only, shared-file rule). Done when US-TRU-04 passes and NFR-5.11 tests pass. Left out without a change request if the slot is not reached (requirements A-11).

### U2 Receipt Intake [R3] (R2 name Ingredient Intake dropped)

- **Purpose**: Turn up to 3 receipt images into a reviewed, confirmed ingredient list.
- **Components**: C-23 image preparation; C-08 **[R3]** ReceiptExtractionService; C-15 ingredient merge (`ingredients.py`); C-06 `ingredient_table.py` widget; C-03 Generator page (creates the page with its upload, review, and confirm sections); C-12 `receipt_extraction_prompt()` and `ReceiptExtractionSchema` in `prompts.py`
- **[R3] Photo part cut** (team decision 1; cut point 2026-12-11 passed): no photo upload area, photo prompt, photo statuses, Source "Photo", alternatives, or "Unknown container" handling. US-UPL-04 and US-REV-04 and the "(Should)" scenarios are marked cut in `stories.md`; Journey B uses its receipt version; the team tells the TA; `vision.md` and `README.md` are updated (R3-Q7 A).
- **[R3] Prototype parts adapted** (D-15): `prepare_image` (C-23, add filename and `PrepareResult`); `Receipt` / `ReceiptLine` schema as the starting point for `ReceiptExtractionSchema`; the `st.data_editor` review-table layout for C-06 `ingredient_table`.
- **Responsibilities**:
  - Validate, resize, and strip EXIF from receipt images; keep them in memory only
  - One vision call per receipt in order; validation retry once per image; per-image status; progress callback ("Reading receipt 2 of 3")
  - Merge items, drop non_food, flag duplicates within and across receipts; review table with highlights, "On receipt" column, Source column ("Receipt 1-3" / "Added by you"), raw receipt text
  - Block confirmation until review is complete and at most 60 rows; produce `ConfirmedIngredientList`
- **Provides**: `ConfirmedIngredientList` in SessionStore (unchanged contract for U3-U5); the Generator page skeleton
- **Uses**: U1 (models including `ExtractedItem`, `LLMClient`, SessionStore, logging, notices)
- **Prerequisite** **[R3]** (R3-Q12 B): receipt fixtures (the Wegmans receipt from the prototype sample plus at least 2 more, blurred, with expected-ingredients JSON) in `tests/fixtures/receipts/` by 2026-12-15 noon ET. **[S4]** Superseded by NFR-5.5 [B&T]: delivered as 3 Wegmans receipts (third added 2026-12-16) with store-masked card numbers and team-reviewed expected files; the prototype sample image was not used. U2 Code Generation may start before then using `FakeLLMClient`; the live receipt test and U2 Gate 2 wait for the fixtures. **Open**: the Wegmans receipt *image* is not in the repository (the prototype has only its 13 extracted lines); whoever has it adds it with the other fixtures.
- **Definition of done**: Journey A steps 1-5 and **[R3]** Journey B steps 2-3 (receipt version) pass with `FakeLLMClient` and one manual real-API run; live receipt test reports the extraction percentage; PBT invariants for merging (no non_food rows; every food item appears exactly once with its source label; every unclear item stays "needs review" until resolved)

### U3 Recipe Engine

- **Purpose**: Create checked meal plans and handle Plan B, used by Generator, Planner, and follow-ups.
- **Components**: C-09 RecipePipeline; C-12 `prompts.py` (owner; generation and revision prompts); C-16 calories; C-17 checks; C-18 dietary rules; C-19 reference search; C-06 `preference_form.py` and `plan_view.py` widgets; **[R3]** C-27 ingredient icons (Could: `domain/ingredient_art.py`, `ui/widgets/ingredient_icon.py`, `load_icon_catalog`; prototype `closest_name` adapted, D-13, D-15); C-03 Generator page (adds preferences and results sections); typed loaders for `reference_recipes.json` and `dietary_terms.json` (added to C-25); data files `data/reference_recipes.json` and `data/dietary_terms.json`
- **Responsibilities**:
  - Reference lookup, generation, Python calorie totals, all checks, up to 2 revisions (3 calls)
  - Plan B, `insufficient_ingredients`, and `no_safe_plan` outcomes (design decision D-1)
  - Dietary conflict detection from the team's term list plus model tags; dietary problems are never a "change"
  - Dish cards, plan totals, Plan B explanation and labels, notices on results
- **Provides**: `RecipePipeline.run(PlanRequest) -> PipelineResult`; plan view widget
- **Uses**: U1; U2's confirmed list at integration (a sample confirmed list until U2 is ready, Q2 A)
- **Data gate** **[R3]** (R3-Q13 B, replaces Follow-Up 2 A): after U3 Functional Design defines the format, AI drafts `data/dietary_terms.json`; the team reviews and corrects it; Code Generation for the dietary check (C-18 and the dietary part of C-17) starts only after that review. Other U3 steps proceed meanwhile. The draft is never used by code before review (no placeholder).
- **[R3] Prototype clean-up at the end of U3** (R3-Q9 A): once `match_icon` exists, delete `src/receiptchef/kitchen.py` and `tests/test_prototype.py`; their sample data is read from snapshot `e797206` by the U1 Could slot. **[S4] Done** at U3 Gate 2 (U3-D16, commit `4e51005`).
- **Definition of done**: Journey A steps 6-7, Journey B steps 1 and 4-6 and 8 (**[R3]** using a sample confirmed list that includes peanuts until U2 is ready), Journey C step 1 pass; **[R3]** if the Could slot is reached, US-RES-01 Scenario 4 (icons) passes; "at most 3 generation calls" tested with `FakeLLMClient`; PBT invariants for calorie totals and checks; team has reviewed the AI-drafted `reference_recipes.json`

### U4 Follow-Up

- **Purpose**: Let users change or ask about the current plan with buttons or chat.
- **Components**: C-10 FollowUpService; C-06 `followup_panel.py` widget; C-12 `explain_prompt()` and `chat_prompt()` in `prompts.py`; C-03 Generator page (adds the follow-up panel); C-07 SessionStore additions (plan history, conversation, if not already in U1)
- **Responsibilities**:
  - Fixed routing of the 7 buttons (explain-only vs plan-change); "What else do I need to buy?" with no model call
  - Chat with `answer` / `plan_change` / `declined` replies; plan changes go through RecipePipeline
  - Keep the previous plan for "Other meals"; conversation is session only
- **Provides**: follow-up panel reused by the Planner page
- **Uses**: U1, U3 (RecipePipeline, plan view); `domain.shopping.additional_items` (see note in Section 3)
- **Definition of done**: Journey A steps 8-9, Journey B step **[R2]** 7, Journey C step 2 pass; chat cannot override dietary preferences (US-PLB-03 Scenario 5)

### U5 Planner

- **Purpose**: Turn a meal description, or a Generator plan, into a combined shopping list.
- **Components**: C-11 PlannerService; C-20 shopping list builder (`shopping.py`); C-04 Planner page; C-06 `shopping_list_view.py` widget
- **Responsibilities**:
  - Planner requests through RecipePipeline; Generator-to-Planner handoff with no model call
  - Combine quantities, attach store-unit hints, auto-mark and manually mark "already have"
  - Recalculate the list whenever the plan changes
- **Uses**: U1, U3 (RecipePipeline, plan view, **[R3]** icon widget), U4 (follow-up panel on the Planner page; **[R3]** U4 is built before U5 now, so the panel is added during U5 Code Generation)
- **[R3] Prototype parts adapted** (D-15): "To buy" / "Already have" two-column layout from the prototype grocery tickets; icons via C-27 (Could, FR-9.11).
- **Definition of done**: Journey C steps 3-4 and Journey D pass; **[R3]** US-PLN-02 Scenario 4 (icons) passes if built; PBT invariants for shopping lists (combined totals equal the sum across dishes; marking never adds to-buy items)

---

## 3. Code Organization Strategy (Greenfield)

**Source layout**: the layered layout approved in Application Design (Q1 B) is used:

```text
src/receiptchef/
+-- app.py
+-- ui/        (pages, widgets, session.py)
+-- services/  (extraction_service, recipe_pipeline, followup_service, planner_service, prompts)
+-- domain/    (models, results, ingredients, calories, checks, dietary, reference_search, shopping)
+-- infra/     (config, llm_client, image_prep, preferences_store, data_loader, logging_setup)
```

> **[S4] As built (2026-12-16)**: tests are flat files in `tests/` with a unit prefix (`test_u2_*.py` to `test_u5_*.py`; U1 files and `test_u1_sample_*.py`), and the integration checkpoints live in those files (U2-D13, U3-D15). The unit folders and `tests/integration/` below were not created.

**Deviation from the default monolith pattern**: `code-generation.md` suggests `src/{unit-name}/` for multi-unit monoliths. ReceiptChef keeps the approved **layered source layout** instead, because units cut across layers (for example U3 has domain, service, and UI parts). Units are tracked by **file ownership** (table below). Tests follow the unit pattern:

```text
tests/
+-- fakes/fake_llm_client.py      (U1)
+-- strategies.py                 (U1 creates; each unit adds its strategies)
+-- u1_foundation/
+-- u2_receipt_intake/           ([R3] R2 name u2_ingredient_intake dropped)
+-- u3_recipe_engine/
+-- u4_follow_up/
+-- u5_planner/
+-- integration/                  (journey checkpoints, Section 5)
+-- fixtures/receipts/            (Q7 A; [R3] at least 3 receipts, R3-Q12 B)
                                  ([R3] fixtures/photos/ cut)
```

**File ownership**:

| File | Owner unit | Other units that add to it |
|---|---|---|
| `app.py`, `ui/session.py`, `ui/pages/onboarding.py`, `ui/pages/settings.py`, `ui/widgets/notices.py` | U1 | U4 (session additions if needed); **[R3]** U2 photo reminder removed |
| `domain/models.py`, `domain/results.py` | U1 | All (new models; field changes per Q4 A rule) |
| `infra/*` (all except `image_prep.py`) | U1 | U3 (typed loaders in `data_loader.py`, **[R3]** `load_icon_catalog`) |
| **[R3]** `infra/image_prep.py` | U2 (C-23; corrects R2 table, which listed all of `infra/` under U1) | - |
| **[R3]** `infra/sample_llm_client.py`, `data/sample/*` | U1 (Could slot) | - |
| **[R3]** `src/receiptchef/assets/*` | U1 (restores from snapshot) | U3 (icon catalog is read by C-27) |
| **[R3]** `domain/ingredient_art.py`, `ui/widgets/ingredient_icon.py` | U3 | U5 (uses) |
| `ui/pages/generator.py` | U2 | U3 (preferences, results), U4 (follow-up panel), **[R3]** U1 Could slot (sample receipt button and banner) |
| `ui/widgets/ingredient_table.py`, `services/extraction_service.py`, `domain/ingredients.py` | U2 | - |
| `services/prompts.py` | U3 | U2 (**[R3]** `receipt_extraction_prompt`, `ReceiptExtractionSchema`), U4 (`explain_prompt`, `chat_prompt`) |
| `services/recipe_pipeline.py`, `domain/calories.py`, `domain/checks.py`, `domain/dietary.py`, `domain/reference_search.py`, `ui/widgets/preference_form.py`, `ui/widgets/plan_view.py`, `data/*.json` | U3 | - |
| `services/followup_service.py`, `ui/widgets/followup_panel.py` | U4 | - |
| `services/planner_service.py`, `domain/shopping.py`, `ui/pages/planner.py`, `ui/widgets/shopping_list_view.py` | U5 | U4 (`additional_items`, see note) |

**Note on `domain/shopping.py`** **[R3]**: U4 is built before U5 (sequential, R3-Q2 A), so U4 creates `domain/shopping.py` with `additional_items(plan)` only; U5 owns the file and adds the rest.

**Shared-file rule**: when a unit adds to a file owned by another unit, it adds new functions or sections only and does not change existing ones without the owner's agreement (same rule as Q4 A).

---

## 4. Shared Contracts (Q4 A)

| Contract | Defined in | Change rule |
|---|---|---|
| `domain/models.py`, `domain/results.py` | U1 (initial set: preferences, ingredient rows, recipe preferences, plan, results; **[R3]** `ExtractedItem`, `IngredientRow`, and `ImageExtraction` as reduced in Application Design Revision 3 (D-12), so U2 needs no field-change note; `IconEntry` / `IconCatalog` are added by U3) | Later units may **add** models. Changing an existing field requires a short note in the changing unit's Functional Design and agreement from the owners of affected units. |
| `LLMClient` protocol, `FakeLLMClient` | U1 | Same rule |
| `PlanRequest` / `PipelineResult` | U3 | Same rule; U4 and U5 are the affected units |

---

## 5. Integration Checkpoints (Q6 A)

After each unit, run the journey steps that unit enables: automated with `FakeLLMClient` (~~in `tests/integration/`~~ **[S4]** in the flat `tests/` folder; see `construction/build-and-test/integration-test-instructions.md`) and **one manual run with the real API**.

| After | Checkpoint |
|---|---|
| U1 | App starts; setup message without key; onboarding save / reload / edit / clear |
| U2 | Journey A steps 1-5; **[R3]** Journey B steps 2-3 (receipt version) |
| U3 | Journey A steps 6-7; Journey B steps **[R2]** 1, 4-6, and 8; Journey C step 1 |
| U4 | Journey A steps 8-9; Journey B step **[R2]** 7; Journey C step 2 |
| U5 | Journey C steps 3-4; Journey D (all steps); follow-up panel on the Planner page |
| **[R3]** U1 Could slot | US-TRU-04 with no API key and with sample mode turned on in Settings |
| **[R3]** Full | Journeys A-D end to end; Journey B uses its receipt version |

---

## 6. Prerequisites and Gates

| Item | Who | When | Blocks |
|---|---|---|---|
| Unit owners agreed and recorded | Whole team | **[R2]** Done: recorded 2026-12-05 (Section 1) | ~~Construction start~~ (cleared) |
| **[R3]** Revision 3 approved | Shuyi for the team (R3-Q3 A) | 2026-12-14 evening | All Construction |
| **[R3]** Receipt fixtures (R3-Q12 B; **[S4]** delivered as 3 Wegmans receipts with store-masked card numbers, NFR-5.5 [B&T]): the Wegmans receipt from the prototype sample plus at least 2 more (other stores preferred), card numbers and loyalty IDs blurred, each with an expected-ingredients JSON, in `tests/fixtures/receipts/` | Team (the Wegmans image's owner adds it; collectors of the other 2 to be named by the team) | 2026-12-15 noon ET | U2 live receipt test and U2 Gate 2 (U2 code may be generated before) |
| ~~**[R2]** 6 photo fixtures~~ | - | - | **[R3] Cut** with the photo part |
| ~~**[R2]** Photo cut decision (end of 2026-12-11)~~ | - | - | **[R3] Applied** 2026-12-14 (team decision 1) |
| **[R3]** `data/dietary_terms.json` drafted by AI in the format defined by U3 Functional Design (R3-Q13 B) | AI | Right after U3 Gate 1 | Team review |
| `data/dietary_terms.json` reviewed and corrected | Team | **[R3]** Within about 2 hours of the draft, 2026-12-15 | U3 Code Generation for the dietary check |
| `data/reference_recipes.json` drafted | AI | During U3 Code Generation | - |
| `data/reference_recipes.json` reviewed | Team | Before U3 Gate 2 | U3 completion |
| **[R3]** Ingredient-art credit (who made the icons, under which license) | Team | Done 2026-12-14: Hefeng Zhang (README Credits) | - |
| **[R3]** Tell the TA about the photo cut | Team (R3-Q7 A) | 2026-12-15 | - |

**U3 Code Generation ordering**: the U3 code generation plan puts the dietary-check steps (C-18 and the dietary part of C-17, with their tests) after an explicit gate step "`dietary_terms.json` reviewed by the team". Other U3 steps may run before the gate. **[R3]** The AI draft is not used by any generated code or test until the team has reviewed it.

---

## 7. Estimated Schedule

**[R3] Re-planned 2026-12-14** (R3-Q4 A). All times ET. Deadline 2026-12-16 11:59 PM. ~~Revision 2 windows (U1 12-06 to 12-07, U2 / U3 12-08 to 12-11, U4 / U5 12-11 to 12-13, Build and Test 12-14 to 12-15)~~ were missed because Construction had not started.

| Window | Work | Gates (Shuyi approves) |
|---|---|---|
| Dec 14, evening | Approve Revision 3. **U1 Foundation**: Functional Design, NFR Requirements (incl. PBT-09 Hypothesis), NFR Design, Code Generation plan; then code (incl. prototype handling, Section 2 U1) | U1 Gate 1, U1 Gate 2 |
| Dec 15, morning | **U2 Receipt Intake** (receipt fixtures due at noon; live receipt test after noon). **U3 Recipe Engine** design; AI drafts `dietary_terms.json`; team reviews it while non-dietary U3 code is generated | U2 Gate 1, U2 Gate 2 (after fixtures), U3 Gate 1 |
| Dec 15, early afternoon | **U3** dietary-check code after review; `reference_recipes.json` drafted and reviewed; icons (Could); delete `kitchen.py` and `tests/test_prototype.py` | U3 Gate 2 |
| Dec 15, afternoon and evening | **U4 Follow-Up**, then **U5 Planner** (adds the follow-up panel to the Planner page); then the **U1 Could slot** (sample mode) if time allows | U4 Gates 1-2, U5 Gates 1-2, Could slot Gates 1-2 |
| Dec 16, until 6 PM | **Build and Test**: full test run with coverage, ruff, mypy, PBT seeds; live receipt test; calorie spot check; manual quality checklist QC-1 to QC-13; journeys A-D; README final pass | Build and Test gate |
| Dec 16, 6 PM to 11:59 PM | Buffer and submission | - |

**If the schedule slips** (R3-Q5 A): no further feature cuts. Test depth is reduced first: coverage may go below 80% (NFR-5.1), but dietary-safety tests, calorie-total tests, and the blocking PBT rules (PBT-02, 03, 07, 08, 09) stay. Could items (icons, sample mode) are built only if their slot is reached (requirements A-11).

**Priority**: ~~photo work is cut first (CR-CQ4 A)~~ **[R3]** done.
