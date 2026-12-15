# ReceiptChef - Application Design Plan

**Stage**: INCEPTION - Application Design
**Inputs**: `requirements.md`, `stories.md`, `personas.md`, `execution-plan.md` (all approved)
**Outputs**: `aidlc-docs/inception/application-design/` - `components.md`, `component-methods.md`, `services.md`, `component-dependency.md`, `application-design.md`

Please answer the questions in Section 3 by filling in the letter after each `[Answer]:` tag. If you choose Other, describe your choice on the line after the tag. Detailed business rules (exact check logic, calorie rules, prompt wording) are decided later in Functional Design; these questions are about structure.

---

## 1. Draft Component List (for Reference)

This is my starting point. Your answers may change how these are grouped or split.

| Component | Purpose | Main stories |
|---|---|---|
| UI pages (Streamlit) | Onboarding, Generator, Planner, settings, shared follow-up panel | All |
| Session state store | Holds images, ingredient list, plans, conversation for the session | UPL, REV, FUP, PLN, ERR |
| Preferences store | Reads, writes, clears the local preferences JSON file | ONB |
| LLM client | The only module that calls the Anthropic API; retry, token limit, model name | All model-using stories, ERR-01 |
| Image preparation | Validate, resize, strip EXIF | UPL-01, TRU-02 |
| Receipt extractor | Vision call(s), schema validation, merge across receipts, duplicate flags | UPL-02, UPL-03, REV-01 |
| Reference recipe lookup | Search `data/reference_recipes.json` | GEN-02 |
| Calorie calculator | Per-dish and plan totals in Python | GEN-02, RES-02 |
| Constraint checker | Time, calories, cuisine, dish count, dietary, unconfirmed ingredients | GEN-02, PLB-03 |
| Recipe pipeline service | Lookup -> generate -> calculate -> check -> revise (max 2) -> Plan B | GEN-02, PLB-01 to 03, FUP-09, PLN-01 |
| Follow-up service | Action buttons and chat, routed to explain-only or plan-change | FUP-01 to 09 |
| Shopping list builder | Combine quantities, store units, "already have" marking | PLN-02 to 04 |
| Domain models (Pydantic) | All structured objects | All |

---

## 2. Execution Checklist

- [x] **Step 1 - Components**
  - [x] 1.1 Finalize component list and package layout (Q1)
  - [x] 1.2 Define UI structure (Q2) and session state approach (Q3)
  - [x] 1.3 Write responsibilities and interfaces for each component
- [x] **Step 2 - Methods**
  - [x] 2.1 Write method signatures with input and output types for each component
  - [x] 2.2 Define the LLM client interface and test fake (Q12)
  - [x] 2.3 Define the error types or result objects (Q11)
- [x] **Step 3 - Services**
  - [x] 3.1 Define the recipe pipeline service and how Generator, Planner, and follow-up reuse it (Q5)
  - [x] 3.2 Define extraction orchestration (Q6)
  - [x] 3.3 Define follow-up and chat routing (Q7)
  - [x] 3.4 Define where dietary checking and store units come from (Q8, Q9)
  - [x] 3.5 Define prompt organization (Q4)
- [x] **Step 4 - Dependencies**
  - [x] 4.1 Dependency matrix (no cycles; UI depends on services, services on domain and LLM client)
  - [x] 4.2 Data flow diagrams for Journeys A-D
  - [x] 4.3 Preferences file location (Q10)
- [x] **Step 5 - Consolidate and validate**
  - [x] 5.1 Write `application-design.md` combining all artifacts
  - [x] 5.2 Check every story maps to at least one component
  - [x] 5.3 Validate Mermaid and ASCII diagrams

### Mandatory Artifacts
- [x] Generate components.md with component definitions and high-level responsibilities
- [x] Generate component-methods.md with method signatures (business rules detailed later in Functional Design)
- [x] Generate services.md with service definitions and orchestration patterns
- [x] Generate component-dependency.md with dependency relationships and communication patterns
- [x] Validate design completeness and consistency

---

## 3. Questions

## Question 1
**Package layout.** How should code inside `src/receiptchef/` be organized?

A) Flat: one module per component (for example `llm_client.py`, `extraction.py`, `pipeline.py`, `checks.py`, `shopping.py`, `preferences.py`, `models.py`, `app.py`). Simple to navigate for a small team.

B) Layered subpackages: `ui/`, `services/`, `domain/` (models and pure functions), `infra/` (LLM client, image preparation, preferences file)

C) Feature subpackages: `generator/`, `planner/`, `shared/` (pipeline, checks, LLM client, models)

D) Other (please describe after [Answer]: tag below)

[Answer]: B

## Question 2
**UI structure.** How should the Streamlit UI be organized?

A) Streamlit multipage app: separate pages for Generator, Planner, and Settings, with onboarding shown on first launch

B) One `app.py` with tabs for Generator and Planner, and settings in the sidebar

C) One `app.py` with sidebar navigation between Generator, Planner, and Settings

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 3
**Session state.** How should the UI read and write session data?

A) A typed session-state wrapper (one component with methods such as `get_confirmed_list()` and `set_current_plan()`), so pages never use raw `st.session_state` keys

B) Pages use `st.session_state` directly with shared key constants

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 4
**Prompt organization.** Where should system prompts and prompt templates live?

A) A dedicated `prompts.py` module with one function per prompt (for example `build_generation_prompt(...)`)

B) Plain-text template files in a `prompts/` directory, loaded at runtime

C) Inline in each service

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 5
**Pipeline reuse.** Generator, Plan B, Planner, and plan-changing follow-ups all need generate -> calculate -> check -> revise. How should this be shared?

A) One `RecipePipeline` service with a request object describing the source (receipt list, Planner description, or follow-up change) and the current plan; all callers use it

B) Separate services for Generator, Planner, and follow-up that share the calculator and checker functions but each run their own loop

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 6
**Receipt extraction calls.** How should up to three images be sent to the model?

A) One vision call per image, run one after another, then merged by the app (makes it easy to report which image failed, US-UPL-03)

B) One vision call per image, run at the same time (faster), then merged by the app

C) One vision call containing all images, with the model told to label which image each item came from

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 7
**Follow-up and chat routing.** How should the app decide whether a request only explains or changes the plan?

A) Action buttons are fixed: each button is known to be explain-only or plan-changing. For chat, the model returns a structured response of type "answer" or "plan change"; plan changes then go through the pipeline checks.

B) Same as A, but chat can only answer questions; to change the plan the user must use a button

C) Every follow-up (button or chat) always returns a full revised plan, even for explanations

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 8
**Dietary check source.** How should the constraint checker detect dietary conflicts (for example peanuts in US-PLB-03)?

A) Both: a bundled term list per restriction (for example `data/dietary_terms.json`: peanuts -> peanut, groundnut, peanut oil, satay ...) checked in Python, **plus** the model must tag each ingredient with any allergens or restriction conflicts it knows of. A conflict from either source fails the check.

B) Bundled term list only (deterministic, easy to test, may miss unusual names)

C) Model tags only (flexible, but not deterministic)

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 9
**Store-purchase units for the shopping list** (US-PLN-02). Where do they come from?

A) The model includes a suggested store unit for each ingredient when it generates the recipe; the shopping-list builder combines quantities in Python and uses the model's unit suggestion

B) A separate model call when the shopping list is built, given the combined quantities

C) A small bundled lookup table (for example `data/store_units.json`) for common items, with the model's suggestion as a fallback

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 10
**Preferences file location** (git-ignored, NFR-2.7).

A) In the user's home directory: `~/.receiptchef/preferences.json` (outside the repository, so it can't be committed by mistake)

B) In the project folder: `.receiptchef/preferences.json`, listed in `.gitignore`

C) Configurable through an environment variable, defaulting to option A

D) Other (please describe after [Answer]: tag below)

[Answer]: B

## Question 11
**Error handling style between components.**

A) Typed exceptions (for example `ExtractionError`, `LLMUnavailableError`, `PlanConflict`), caught in the UI layer, which shows the friendly message

B) Result objects returned from services (for example `PipelineResult` with status `ok`, `plan_b`, `no_safe_plan`, or `error`); exceptions only for unexpected failures

C) Other (please describe after [Answer]: tag below)

[Answer]: B

## Question 12
**LLM client interface and test fake** (NFR-1.4, NFR-5.3).

A) Define an `LLMClient` protocol (interface) with methods such as `extract_receipt(...)` and `generate_json(...)`; the real Anthropic client and a `FakeLLMClient` with recorded responses both implement it; services receive the client as a constructor argument

B) One concrete Anthropic client module; tests replace it with monkeypatching

C) Other (please describe after [Answer]: tag below)

[Answer]: A

---

## 4. [R2] Revision 2: Ingredient-Photo Recognition (2026-12-05)

**Basis**: `requirements.md` and `stories.md` Revision 2 (approved). The structural question for this revision was asked and answered as CR-Q16 (A) in `requirements/photo-recognition-change-questions.md`: one `IngredientExtractionService` for receipts and photos, a separate photo prompt, and a shared `ExtractedItem` model with `source_kind`. No further questions were needed; smaller follow-on choices are recorded as D-7 to D-11 in `components.md` Section 3 for review.

### 4.1 Revision Checklist

- [x] R2.1 Rename C-08 to `IngredientExtractionService`; receipts-then-photos orchestration, `image_kind` status mapping, progress callback (components, methods, services)
- [x] R2.2 Replace `ReceiptItem` with `ExtractedItem`; extend `IngredientRow`, `ImageExtraction`, `SourceKind` (component-methods)
- [x] R2.3 Add `photo_extraction_prompt`; rename `extraction_prompt` to `receipt_extraction_prompt`; extraction schemas with `image_kind`
- [x] R2.4 Add `resolve_unclear`; extend `merge_extractions` and `to_confirmed` (cross-source duplicates, source labels, 60-row block)
- [x] R2.5 UI: two upload areas, framing reminder, table Source / original-text / alternatives; SessionStore images by kind
- [x] R2.6 Logging counts; privacy, prompt-injection, and cost rows in cross-cutting patterns; test fixtures and strategies
- [x] R2.7 Journey data flows: Journey A receipt-only call shape; Journey B photo intake sequence diagram with text alternative (Mermaid validated: alphanumeric participant IDs, no semicolons or unescaped quotes in messages)
- [x] R2.8 Story coverage (35 stories); regenerate consolidated `application-design.md` from the four artifacts (verified identical to the four sources)

---

## 5. [R3] Revision 3: Photos Cut, Prototype as Reference (2026-12-14)

**Basis**: `requirements.md` and `stories.md` Revision 3 (for team review together with this revision). Structural choices were answered in `requirements/scope-cut-replan-questions.md`: R3-Q6 A (remove the photo design; U2 back to Receipt Intake), R3-Q9 A (delete prototype files when replaced), R3-Q10 B (icons on dish lists and the shopping list), R3-Q11 B (sample mode). Smaller follow-on choices are recorded as D-12 to D-15 in `components.md` Section 3 for review.

### 5.1 Revision Checklist

- [x] R3.1 Remove the photo design (D-12): `SourceKind`, photo fields, `wrong_area` / `no_food`, `photo_extraction_prompt`, `PhotoExtractionSchema`, `resolve_unclear`, `photo_framing_reminder`, kind-keyed images; reduce D-7 and D-8; cut D-9 and D-10; update D-11 (`ReceiptExtractionService`)
- [x] R3.2 Add C-27 ingredient icons (Could): `IconEntry` / `IconCatalog`, `match_icon`, `ingredient_icon.icon_html`, `load_icon_catalog`, assets folder (D-13)
- [x] R3.3 Add C-28 `SampleLLMClient` (Could): recorded responses validated against the requested schema, no service import, `unavailable` for unrecorded requests; app shell, settings toggle, SessionStore flag, sample banner (D-14)
- [x] R3.4 Record the prototype reference map (D-15): adopted, not adopted, dropped; assets from snapshot `e797206`
- [x] R3.5 Services: S-1 receipts only; cross-cutting rows (prompt injection, cost, privacy, sample mode)
- [x] R3.6 Dependencies: matrix rows (ReceiptExtractionService, C-27, C-28), local files include `assets/`, Journey A call shape, Journey B receipt intake sequence diagram with text alternative (Mermaid checked: alphanumeric participant IDs, no semicolons or unescaped quotes in messages), story coverage 34 active stories
- [x] R3.7 Regenerate consolidated `application-design.md` from the four artifacts (generator verified to reproduce the Revision 2 file exactly before use)
