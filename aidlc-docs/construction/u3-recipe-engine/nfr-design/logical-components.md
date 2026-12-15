# U3 Recipe Engine - Logical Components

**Stage**: CONSTRUCTION - NFR Design (minimal) | **Unit**: U3 Recipe Engine | **Date**: 2026-12-15

## 1. Files Created or Changed by U3

| File | Component | New / changed | Contents |
|---|---|---|---|
| `src/receiptchef/domain/calories.py` | C-16 | New | `apply_totals`, `display_kcal`, `display_total_kcal` |
| `src/receiptchef/domain/dietary.py` | C-18 | New | `TermEntry`, `DietaryTerms`, `find_conflicts`, `text_words` |
| `src/receiptchef/domain/checks.py` | C-17 | New | `check_plan`, `changes_from_request`, `purchase_label`, `is_blocking`, `confirmed_match` |
| `src/receiptchef/domain/reference_search.py` | C-19 | New | `ReferenceDish`, `ReferenceData`, `find_references` |
| `src/receiptchef/domain/ingredient_art.py` | C-27 (Could) | New | `IconEntry`, `IconCatalog`, `match_icon` |
| `src/receiptchef/services/prompts.py` | C-12 | Changed (U3 owns) | `GeneratedIngredient`, `GeneratedDish`, `GenerationSchema`, `to_meal_plan`, `generation_prompt`, `revision_prompt` |
| `src/receiptchef/services/recipe_pipeline.py` | C-09 | New | `PlanRequest`, `RecipePipeline` |
| `src/receiptchef/infra/data_loader.py` | C-25 | Changed (additive) | `load_reference_recipes`, `load_dietary_terms`, `load_icon_catalog` (Could) |
| `src/receiptchef/services/registry.py` | - | Changed | `Services.pipeline`; `make_services(llm, reference, terms)` |
| `src/receiptchef/app.py` | C-01 | Changed | Loads the data files once; passes the icon catalog (Could); data-file error message |
| `src/receiptchef/ui/widgets/preference_form.py`, `plan_view.py`, `ingredient_icon.py` (Could) | C-06 | New | Section 2-4 of `frontend-components.md` |
| `src/receiptchef/ui/pages/generator.py` | C-03 | Changed (new sections) | Preferences and plan sections |
| `data/reference_recipes.json`, `data/dietary_terms.json` | data | New | AI drafts; team reviews |
| `src/receiptchef/kitchen.py`, `tests/test_prototype.py` | prototype | Deleted | U3-D16 |
| `tests/strategies.py`, `tests/u3_data.py`, `tests/test_u3_*.py` | tests | New / changed | |

## 2. Dependencies

```text
ui/pages/generator.py --> ui/widgets/preference_form.py, plan_view.py (--> ingredient_icon.py)
                      --> services/recipe_pipeline.py
services/recipe_pipeline.py --> services/prompts.py, domain/checks.py, domain/calories.py,
                                domain/reference_search.py, infra/llm_client.py (protocol),
                                infra/logging_setup.py
domain/checks.py --> domain/dietary.py, domain/calories.py, domain/ingredients.py (normalize_name)
infra/data_loader.py --> domain/dietary.py, domain/reference_search.py, domain/ingredient_art.py
```

Text alternative: the page uses the two widgets and the pipeline. The pipeline uses prompts, checks, calories, reference search, the client protocol and logging. Checks use dietary rules, calories and U2's name normalization. The loader builds the domain data types. Domain imports no infra, service or UI code.
