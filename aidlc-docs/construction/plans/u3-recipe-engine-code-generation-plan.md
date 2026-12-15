# U3 Recipe Engine - Code Generation Plan

**Stage**: CONSTRUCTION - Code Generation, Part 1 (Planning) | **Unit**: U3 Recipe Engine | **Date**: 2026-12-15
**This plan is the single source of truth for U3 Code Generation (Gate 2).** Application code goes in the workspace root (`src/receiptchef/`, `data/`, `tests/`); only markdown summaries go in `aidlc-docs/construction/u3-recipe-engine/code/`.

## Unit Context

- **Stories**: US-GEN-01, US-GEN-02, US-RES-01 (Scenario 4 only if Q2 A), US-RES-02, US-PLB-01, US-PLB-02 (Scenario 2 handoff is U5), US-PLB-03 (Scenario 5 is verified at U4), US-TRU-03; plus the U1 regenerate offer (US-ONB-03 Scenario 3).
- **Dependencies**: U1 (models, client, session, notices, loader, logging), U2 (confirmed list, `normalize_name`, Generator page). Provides `RecipePipeline.run(PlanRequest) -> PipelineResult` and `plan_view` to U4 and U5.
- **Design**: `aidlc-docs/construction/u3-recipe-engine/`; decisions U3-D1 to U3-D16; Q1 and Q2 as answered at Gate 1.
- **Data gates** (`unit-of-work.md` Section 6): `data/dietary_terms.json` is drafted by AI right after Gate 1 and reviewed by the team; **Steps 10 onward wait for that review (Step 9)**. `data/reference_recipes.json` is drafted in Step 4 and reviewed by the team before Gate 2.
- **Rule during generation (standing rule)**: any design decision taken while coding is first written into the U3 design files (and `component-methods.md` if a method changes), with a requirements / stories impact check, before the dependent code.

## Steps

### Before the dietary review
- [x] **Step 1 - Generation schema**: `GeneratedIngredient`, `GeneratedDish`, `GenerationSchema`, `to_meal_plan` in `services/prompts.py`; tests (TP-U3-7 schema part, limits, `transform_schema` works).
- [x] **Step 2 - `domain/calories.py`**: `apply_totals`, `display_kcal`, `display_total_kcal` (BR-C1 to BR-C3); tests TP-U3-1 and examples (512.6 style rounding is not possible with whole-number estimates; 450 + 520 = 970).
- [x] **Step 3 - `domain/reference_search.py` + `load_reference_recipes`**: types, ranking (BR-G2), loader validation; tests TP-U3-8 and TP-U3-7 (data part).
- [x] **Step 4 - Draft `data/reference_recipes.json`**: about 30 dishes per cuisine (90), `reviewed_by: null`; a test that it loads. **Team review before Gate 2.**
- [x] **Step 5 - Prompts**: `generation_prompt`, `revision_prompt` (BR-P1, BR-P2, BR-T6, BR-T7, Q1 answer); tests: rules present, data block holds all user text, injection text stays inside the block, revision lists every problem.
- [x] **Step 6 - `domain/checks.py` (non-dietary part)**: time, calories, cuisine, dish count, unconfirmed (BR-K1 to BR-K5), `changes_from_request`, `purchase_label`, `is_blocking`; tests TP-U3-2, TP-U3-4, TP-U3-6.
- [x] **Step 7 - `ui/widgets/preference_form.py`** (BR-F1 to BR-F4).
- [x] **Step 8 - (Could, only if Q2 A) Icons**: `domain/ingredient_art.py` (`match_icon`, adapted from the prototype `closest_name`), `load_icon_catalog`, `ui/widgets/ingredient_icon.py`; tests TP-U3-9 and US-RES-01 Scenario 4 examples.

### Gate
- [x] **Step 9 - GATE: `data/dietary_terms.json` reviewed by the team** (`reviewed_by` filled in). The AI draft is written right after Gate 1 approval and is not used by any code or test before this step. **Done 2026-12-15: reviewed by ShuYi Wang, corrections applied (audit.md).**

### After the dietary review
- [x] **Step 10 - `domain/dietary.py` + `load_dietary_terms`**: `TermEntry`, `DietaryTerms` (validation: all 11 options, no `includes` cycles, reviewed), `find_conflicts` (BR-T1 to BR-T5); tests TP-U3-3 with hand-made terms, the peanut examples of US-PLB-03 Scenario 1, "eggplant" not eggs, "peanut butter" not dairy, step text caught; a test that the reviewed shipped file loads.
- [x] **Step 11 - Dietary in `check_plan`** (BR-K6, BR-T4) and tests.
- [x] **Step 12 - `services/recipe_pipeline.py`**: `PlanRequest`, `RecipePipeline.run` (BR-G1 to BR-G10, BR-B1 to BR-B5, PU3-1); tests: ok on call 1; revise then ok; Journey B (peanut draft, revisions, Plan B with 2 dishes, explanation keeps the allergy); no safe plan withholds the plan; insufficient ingredients; invalid then valid; unavailable stops; never more than 3 calls (TP-U3-5 with Hypothesis); injection text case (US-TRU-03 Scenario 3); log line.
- [x] **Step 13 - Wiring**: `Services.pipeline`, `make_services(llm, reference, terms)`, `app.py` loads data once and shows a plain error if a data file is missing or invalid; U2 tests updated for the new `make_services` signature.
- [x] **Step 14 - `ui/widgets/plan_view.py` and Generator sections 4-5** (frontend-components; BR-P3 to BR-P7, BR-B5 to BR-B7).
- [x] **Step 15 - UI tests** `tests/test_u3_generator_plan.py` (`AppTest`): Journey A steps 6-7, Journey B steps 4-6 and 8, Journey C step 1, no safe plan, unavailable + Try again, regenerate offer. (Integration checkpoint 3.)
- [x] **Step 16 - Prototype clean-up** (U3-D16).
- [x] **Step 17 - Live test** `tests/test_u3_pipeline_live.py` (`@pytest.mark.live`): one Generator request on a fixed confirmed list (Journey A step 6) and one Journey B request; report status, calls used, problems. Run once (up to 6 calls).
- [x] **Step 18 - Quality gates**: ruff, ruff format, mypy strict, pytest with coverage >= 80%, headless start. Report any failure plainly.
- [x] **Step 19 - Code summary** `aidlc-docs/construction/u3-recipe-engine/code/code-summary.md`; update `component-methods.md` if a signature changed.

## Estimated Scope

19 steps; about 9 new source files, 5 changed, 2 data files, 8 test files. Target: Dec 15 morning to early afternoon (`unit-of-work.md` Section 7); Steps 10-19 depend on the team's dietary-terms review.
