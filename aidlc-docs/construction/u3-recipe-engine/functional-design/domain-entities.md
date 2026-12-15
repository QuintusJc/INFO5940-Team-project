# U3 Recipe Engine - Domain Entities

**Stage**: CONSTRUCTION - Functional Design (minimal, R3-Q1 A) | **Unit**: U3 Recipe Engine | **Date**: 2026-12-15
**Builds on**: U1 shared contracts (`MealPlan`, `Dish`, `RecipeIngredient`, `CheckProblem`, `RecipePreferences`, `DietaryPreferences`, `ConfirmedIngredientList`, `PipelineResult`), U2 `normalize_name`; `component-methods.md` C-09, C-12, C-16 to C-19, C-25, C-27
**Decisions**: U3-D1 to U3-D16 in `business-rules.md` Section 8

## 1. Shared Contracts U3 Uses (unchanged)

| Entity | How U3 uses it |
|---|---|
| `RecipePreferences` | Dish count, max total minutes, calorie range, cuisine (FR-4.1) |
| `DietaryPreferences` | `options` and `other_text` from the session copy (BR-P10) |
| `ConfirmedIngredientList` | Names the recipes may treat as "from your list"; `None` for a Planner request from scratch |
| `MealPlan`, `Dish`, `RecipeIngredient` | The plan after conversion from the model schema; `kcal`, `total_kcal`, `is_plan_b`, `changes_from_request`, `purchase_label` are always set by Python (U1-D5) |
| `CheckProblem` | One failed check; `kind` from the fixed set |
| `PipelineResult` | `status`, `plan`, `conflict_explanation`, `missing_ingredients`, `generation_calls`, `problems_last_attempt`, `error_kind` |

No U1 or U2 field changes. New types are added in U3-owned modules (shared-contract rule Q4 A: adding is allowed).

## 2. Request (C-09, `services/recipe_pipeline.py`)

```python
class PlanRequest(FrozenModel):
    source: Literal["generator", "planner", "followup"]
    confirmed: ConfirmedIngredientList | None   # None for Planner from scratch
    description: str | None                     # Planner text, max 500 chars
    preferences: RecipePreferences
    dietary: DietaryPreferences
    current_plan: MealPlan | None               # for follow-up changes
    change: str | None                          # follow-up change as plain text, max 500 chars (U3-D13)
```

## 3. Model Output Schema (C-12, `services/prompts.py`)

```python
class GeneratedIngredient(BaseModel):          # extra="forbid"
    name: str                 # 1-60 chars
    quantity: str             # 1-60 chars, e.g. "300 g", "2 tbsp"
    estimated_kcal: int       # 0-5000, for the listed quantity
    source: Literal["confirmed", "assumed_pantry", "additional"]
    allergen_tags: list[DietaryOption]   # every option this ingredient conflicts with (U3-D5)
    store_unit_hint: str | None          # at most 60 chars, e.g. "1 bunch" (used by U5)

class GeneratedDish(BaseModel):
    name: str                 # 1-80 chars
    cuisine: Literal["chinese", "italian", "mexican"]
    ingredients: list[GeneratedIngredient]   # 1-15
    steps: list[str]          # 1-12 steps, each 1-300 chars

class GenerationSchema(BaseModel):
    outcome: Literal["plan", "insufficient_ingredients"]
    dishes: list[GeneratedDish]              # 1-3
    total_minutes: int                       # 1-600, whole set of dishes (FR-4.3)
    time_assumptions: list[str]              # 0-4, each at most 200 chars
    conflict_explanation: str | None         # at most 300 chars; when the request cannot be fully met
    other_restriction_conflicts: list[str]   # 0-5; free-text restrictions the plan breaks (D-4)
```

`to_meal_plan(schema) -> MealPlan` copies dishes, ingredients and steps; leaves `kcal` / `total_kcal` for `apply_totals`; sets `purchase_label` with `purchase_label(plan)` (BR-B3). Model totals do not exist in the schema, so they cannot be used (US-GEN-02 Scenario 2).

## 4. Bundled Data (C-25 loaders; `data/`)

### 4.1 `data/dietary_terms.json` (R3-Q13 B: AI drafts after Gate 1, team reviews before the dietary-check code)

```json
{
  "format_version": 1,
  "reviewed_by": null,
  "notes": ["optional review notes"],
  "options": {
    "peanuts":  {"terms": ["peanut", "groundnut", "satay"], "exceptions": [], "includes": []},
    "dairy":    {"terms": ["milk", "butter", "cheese"], "exceptions": ["peanut butter", "coconut milk"], "includes": []},
    "vegan":    {"terms": ["honey"], "exceptions": [], "includes": ["vegetarian", "dairy", "eggs"]}
  }
}
```

| Field | Rule |
|---|---|
| `options` | Exactly one entry for each of the 11 `DietaryOption` values (loader rejects missing or unknown keys) |
| `terms` | Words or phrases that mean the option is violated, matched as whole words after normalization (BR-T1) |
| `exceptions` | Phrases removed from the text before this option's terms are matched (for example "peanut butter" for dairy, "eggplant" is already safe as a whole word) |
| `includes` | Other options whose terms also apply (vegan includes vegetarian, dairy, eggs; halal includes no_pork). No cycles (loader check) |
| `reviewed_by` | `null` while AI-drafted; the reviewer writes their name. `load_dietary_terms` **rejects a file with `reviewed_by: null`** (U3-D4), so an unreviewed draft can never be used by the app (R3-Q13 B). Unit tests use small hand-made term sets, never the draft |

Domain type `DietaryTerms` (`domain/dietary.py`): `options: dict[DietaryOption, TermEntry]`, `TermEntry(terms, exceptions, includes)`, optional `notes: list[str]` (review notes; not used by code); method `options_to_check(option) -> list[DietaryOption]` (the option plus its `includes`, recursively). Each option is matched with its own exceptions only (BR-T2).

### 4.2 `data/reference_recipes.json` (AI drafts during U3 Code Generation; team reviews before U3 Gate 2)

```json
{
  "format_version": 1,
  "reviewed_by": null,
  "dishes": [
    {"name": "Tomato and egg stir-fry", "cuisine": "chinese",
     "typical_ingredients": ["eggs", "tomatoes", "green onions", "oil", "salt", "sugar"],
     "typical_minutes": 15}
  ]
}
```

About 30 dishes per cuisine (FR-5.2), 90 in total; names unique; `typical_minutes` 5-180; 3-15 typical ingredients. Domain types `ReferenceDish`, `ReferenceData` (`domain/reference_search.py`).

### 4.3 `assets/ingredient-catalog.json` (Could, C-27; exists, restored by U1)

A JSON list of `{"file", "label", "aliases"}` (27 entries) plus the fallback `assets/bag.webp`. `IconCatalog` wraps the list (`entries`); the loader checks every file exists.

## 5. Session State Used by U3 (C-07, existing methods)

`confirmed_list()`, `recipe_preferences()` / `set_recipe_preferences()`, `push_result()` / `current_result()` / `previous_result()`, `dietary()`, `preferences_changed()` / `set_preferences_changed()`. No new session methods.

## 6. Testable Properties (PBT-01)

| ID | Property | Kind | Component | Rule |
|---|---|---|---|---|
| TP-U3-1 | For any plan, after `apply_totals` every dish `kcal` equals the sum of its ingredients' `estimated_kcal`, and `total_kcal` equals the sum of the dish `kcal` values | Invariant | C-16 | PBT-03 |
| TP-U3-2 | For any plan, request and terms, every ingredient whose source is `confirmed` but whose name matches no confirmed item gets exactly one `unconfirmed_ingredient` problem; ingredients with source `additional` or `assumed_pantry` never do | Invariant | C-17 | PBT-03 |
| TP-U3-3 | For any plan and dietary preferences, if any ingredient carries a tag in the selected options, or any ingredient name, dish name or step contains a term of a selected option (outside its exceptions), `check_plan` returns at least one `dietary` problem | Invariant (safety) | C-17, C-18 | PBT-03 |
| TP-U3-4 | For any problem list, `changes_from_request` never contains text for `dietary`, `unconfirmed_ingredient` or `invalid_estimate` problems, and has one entry per time / calorie / cuisine / dish-count problem | Invariant | C-17 | PBT-03 |
| TP-U3-5 | For any sequence of fake model responses, `RecipePipeline.run` makes at most 3 generation calls; a returned `ok`, `plan_b` or `insufficient_ingredients` plan never has a `dietary` or `unconfirmed_ingredient` problem; `plan_b` plans have `is_plan_b = true` | Invariant (safety) | C-09 | PBT-03 |
| TP-U3-6 | `purchase_label` is `requires_purchases` exactly when some ingredient has source `additional` | Invariant | C-17 | PBT-03 |
| TP-U3-7 | For any valid `GenerationSchema`, `MealPlan`, `DietaryTerms` and `ReferenceData`, JSON round-trip returns an equal value | Round-trip | C-12, C-13, C-18, C-19 | PBT-02 |
| TP-U3-8 | `find_references` returns at most `limit` dishes, all of the requested cuisine (any of the three for No preference), and never ranks a dish with fewer matching ingredients above one with more | Invariant | C-19 | PBT-03 |
| TP-U3-9 | (Could) `match_icon` returns `None` or a catalog file whose label or alias appears as whole words in the name; it is case-insensitive | Invariant | C-27 | advisory (NFR-6.3) |

Example-based tests cover prompts (data blocks, rules present), revision prompts (problems listed), Plan B text, Journey B (peanut sauce flagged, revised, Plan B with 2 dishes), Journey C step 1 (insufficient ingredients), and the UI with `AppTest`. Generators added to `tests/strategies.py` (PBT-07): `generated_plans()`, `plan_requests()`, `dietary_terms()` (small hand-made term sets), `reference_data()`.
