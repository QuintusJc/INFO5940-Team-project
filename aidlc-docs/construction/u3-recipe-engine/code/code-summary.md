# U3 Recipe Engine - Code Summary

**Stage**: CONSTRUCTION - Code Generation, Part 2 | **Unit**: U3 Recipe Engine | **Date**: 2026-12-15
**Plan**: `aidlc-docs/construction/plans/u3-recipe-engine-code-generation-plan.md` (19/19 steps)
**Decisions taken while coding** (recorded before the dependent code): U3-D17 to U3-D24 in `functional-design/business-rules.md`; signature changes in `inception/application-design/component-methods.md` (U3 table).

## Files

| File | New / changed | Contents |
|---|---|---|
| `src/receiptchef/domain/requests.py` | New | `PlanRequest` (U3-D17) |
| `src/receiptchef/domain/calories.py` | New | `apply_totals`, `display_kcal`, `display_total_kcal` (BR-C1 to BR-C3) |
| `src/receiptchef/domain/dietary.py` | New | `text_words`, `TermEntry`, `DietaryTerms` (11 options, no cycles, `options_to_check`), `matched_terms`, `conflicting_options`, `find_conflicts` (BR-T1 to BR-T3, U3-D20) |
| `src/receiptchef/domain/checks.py` | New | `check_plan`, `changes_from_request`, `purchase_label`, `is_blocking`, `confirmed_match`, `in_range` (BR-K1 to BR-K7, BR-B2, BR-B3) |
| `src/receiptchef/domain/reference_search.py` | New | `ReferenceDish`, `ReferenceData`, `overlap`, `find_references` (BR-G2, BR-S1) |
| `src/receiptchef/domain/ingredient_art.py` | New (Could) | `IconEntry`, `IconCatalog`, `match_icon` (from prototype `closest_name`) |
| `src/receiptchef/domain/ingredients.py` | Changed (additive) | public `singular`, `names_match` (U3-D18) |
| `src/receiptchef/services/prompts.py` | Changed | `GeneratedIngredient`, `GeneratedDish`, `GenerationSchema`, `to_meal_plan`, `GENERATION_SYSTEM`, `generation_prompt`, `revision_prompt` (BR-P1, BR-P2, BR-T6, BR-T7) |
| `src/receiptchef/services/recipe_pipeline.py` | New | `RecipePipeline.run` (3-call loop, Plan B, insufficient, no safe plan, unavailable; one log line), `missing_ingredients`, `plan_b_explanation` |
| `src/receiptchef/services/registry.py` | Changed | `Services.pipeline`, `Services.icons`; `make_services(llm, reference, terms, icons=None)` |
| `src/receiptchef/infra/data_loader.py` | Changed (additive) | `load_reference_recipes`, `load_dietary_terms` (rejects unreviewed), `load_icon_catalog` |
| `src/receiptchef/app.py` | Changed | Loads the 3 data files once with the services; plain message on `DataFileError` |
| `src/receiptchef/ui/widgets/preference_form.py` | New | Section 4 form (BR-F1 to BR-F4) |
| `src/receiptchef/ui/widgets/plan_view.py` | New | Plan, Plan B, insufficient, no safe plan display (BR-P3 to BR-P7, BR-B5 to BR-B7, U3-D21) |
| `src/receiptchef/ui/widgets/ingredient_icon.py` | New (Could) | `icon_html` |
| `src/receiptchef/ui/pages/generator.py` | Changed | Sections 4-5, progress labels, Try again, regenerate offer |
| `data/dietary_terms.json` | New | Team-reviewed (ShuYi Wang, 2026-12-15) |
| `data/reference_recipes.json` | New | AI draft, 90 dishes, `reviewed_by: null`: **team review before Gate 2** |
| `src/receiptchef/kitchen.py`, `tests/test_prototype.py` | Deleted | U3-D16; `pyproject.toml` excludes and `test_architecture.py` prototype set removed |
| `tests/u3_data.py`, `tests/strategies.py` | New / changed | Hand-made terms and references; U3 generators (PBT-07) |
| `tests/test_u3_calories.py`, `test_u3_dietary.py`, `test_u3_checks.py`, `test_u3_reference_search.py`, `test_u3_prompts.py`, `test_u3_pipeline.py`, `test_u3_ingredient_art.py`, `test_u3_generator_plan.py`, `test_u3_pipeline_live.py` | New | See below |
| `tests/test_u2_generator_page.py` | Changed | New `make_services` signature |

## Tests and Quality Gates (2026-12-15)

- ruff check and ruff format (src, tests): pass. mypy strict: pass (39 files).
- pytest: **320 passed**, 1 deselected (live); coverage **99%** (U3 modules 100%).
- Headless start: health 200; AppTest of the real app with real data files shows the Generator, no exception.
- Testable properties: TP-U3-1 (`test_u3_calories`), TP-U3-2, 4, 6 (`test_u3_checks`), TP-U3-3 and TP-U3-7 terms (`test_u3_dietary`), TP-U3-5 (`test_u3_pipeline`, Hypothesis response sequences), TP-U3-7 schema / plan (`test_u3_prompts`), TP-U3-7 references and TP-U3-8 (`test_u3_reference_search`), TP-U3-9 advisory (`test_u3_ingredient_art`).
- Team review checks: the shipped terms file loads, contains the added gluten and no-beef terms, and keeps the team decisions (coconut, wine vinegar, vanilla extract, fish, Chinese cooking wines).

## Live Run (NR-U3-11, report only; run once, 2 real calls)

Model `claude-sonnet-5-5`, effort `low`:
- Journey A step 6: `ok` on call 1; Tomato and egg stir-fry (932 kcal) + Garlic bok choy (183 kcal), 25 minutes, confirmed only.
- Journey B (peanuts + halal, 3 dishes, 15 minutes, 400-below 600 kcal): `ok` on call 1; 3 dishes, 15 minutes, 557 / 534 / 495 kcal, no dietary problem.
- Observation: the model kept the confirmed name "chicken thighs" (rule 1, exact confirmed names) rather than writing "halal chicken" (rule 5); the plan view shows "Use halal-certified meat." whenever Halal is selected, so the user still sees the note.

## Requirements and Stories Impact

None from coding (U3-D17 to U3-D24 are internal; U3-D21 adds wording for a case the stories do not describe).
