# ReceiptChef - Unit of Work Plan

**Stage**: INCEPTION - Units Generation (Part 1 approved 2026-11-24; Part 2 generation complete)
**Inputs**: `requirements.md`, `stories.md` (33 stories), `application-design.md` (26 components), `execution-plan.md` (all approved)
**Outputs**: `aidlc-docs/inception/application-design/unit-of-work.md`, `unit-of-work-dependency.md`, `unit-of-work-story-map.md`

ReceiptChef is **one deployable application** (a single local Streamlit app). Units of work here are **modules** inside that app, used to plan, divide, and order Construction work. They are not separate services.

Please answer the questions in Section 3 by filling in the letter after each `[Answer]:` tag. If you choose Other, describe your choice on the line after the tag.

---

## 1. Candidate Decompositions (Reference for Question 1)

### Option A - Five units

| Unit | Contents (components) | Stories |
|---|---|---|
| U1 Foundation | Domain models and results (C-13, C-14), config (C-21), LLM client and `FakeLLMClient` (C-22, T-01), logging (C-26), data loader (C-25), preferences store (C-24), SessionStore (C-07), app shell (C-01), onboarding and settings pages (C-02, C-05), notices widget, Hypothesis strategies (T-02) | ONB-01, 02, 03; TRU-01; ERR-01 |
| U2 Receipt Intake | Image preparation (C-23), extraction service (C-08), ingredient merge (C-15), ingredient table widget, Generator page upload and review sections | UPL-01, 02, 03; REV-01, 02, 03; TRU-02 |
| U3 Recipe Engine | Reference search (C-19), calories (C-16), checks (C-17), dietary rules (C-18), prompts (C-12), RecipePipeline (C-09), preference form and plan view widgets, Generator page results section, `data/reference_recipes.json`, `data/dietary_terms.json` | GEN-01, 02; RES-01, 02; PLB-01, 02, 03; TRU-03 |
| U4 Follow-Up | FollowUpService (C-10), follow-up panel widget | FUP-01 to 09 |
| U5 Planner | PlannerService (C-11), shopping list builder (C-20), Planner page (C-04), shopping list widget | PLN-01 to 04 |

### Option B - Four units
Same as Option A, but U4 Follow-Up is merged into U3 Recipe Engine (17 stories in one unit).

### Option C - Two units (matches story phase labels)
- **Generator unit**: everything in U1-U4 (29 stories)
- **Planner unit**: U5 (4 stories)

| Option | Benefits | Trade-offs |
|---|---|---|
| A | Small units; clear owners; U2 and U3 can be built in parallel after U1 | More hand-offs and per-unit design documents |
| B | Fewer documents; pipeline and follow-up designed together | U3 becomes large |
| C | Matches labels exactly; least overhead | Generator unit is very large and hard to divide among five people |

---

## 2. Execution Checklist (Part 2: Generation)

- [x] **Step 1 - Define units**
  - [x] 1.1 Apply the decomposition from Question 1
  - [x] 1.2 For each unit: purpose, components, responsibilities, interfaces it provides and uses, definition of done
  - [x] 1.3 Document code organization strategy (greenfield): directory layout from `components.md`, which files each unit owns, and shared files
- [x] **Step 2 - Dependencies**
  - [x] 2.1 Unit dependency matrix
  - [x] 2.2 Build sequence and parallel work per Question 2
  - [x] 2.3 Shared contracts and their ownership per Question 4
  - [x] 2.4 Integration checkpoints per Question 6
- [x] **Step 3 - Story map**
  - [x] 3.1 Assign all 33 stories to exactly one primary unit
  - [x] 3.2 Note supporting units for cross-unit stories
  - [x] 3.3 Map journeys A-D to the units they need
- [x] **Step 4 - Team and data**
  - [x] 4.1 Ownership per Question 3
  - [x] 4.2 Bundled data and fixture tasks per Questions 5 and 7
- [x] **Step 5 - Validate**
  - [x] 5.1 Every component in `components.md` belongs to exactly one unit
  - [x] 5.2 Every story is assigned; no dependency cycles between units
  - [x] 5.3 Validate diagrams

### Mandatory Artifacts
- [x] Generate `aidlc-docs/inception/application-design/unit-of-work.md` with unit definitions and responsibilities
- [x] Generate `aidlc-docs/inception/application-design/unit-of-work-dependency.md` with dependency matrix
- [x] Generate `aidlc-docs/inception/application-design/unit-of-work-story-map.md` mapping stories to units
- [x] **Greenfield only**: Document code organization strategy in `unit-of-work.md`
- [x] Validate unit boundaries and dependencies
- [x] Ensure all stories are assigned to units

**Categories evaluated without a question**: *Technical considerations / deployment* - all units ship in one local Streamlit app with the same runtime, so there are no differing scalability or deployment needs. *Code organization* - directory layout was decided in Application Design (Q1: B); Step 1.3 documents file ownership only.

---

## 3. Questions

## Question 1
**Decomposition.** Which decomposition should be used? (See Section 1.)

A) Option A - five units: Foundation, Receipt Intake, Recipe Engine, Follow-Up, Planner

B) Option B - four units: Foundation, Receipt Intake, Recipe Engine with Follow-Up, Planner

C) Option C - two units: Generator, Planner

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 2
**Build sequence.** In what order should units be built in Construction?

A) Foundation first; then Receipt Intake and Recipe Engine **in parallel** (Recipe Engine uses a sample confirmed list until Receipt Intake is ready); then Follow-Up; then Planner

B) Strictly one after another: Foundation -> Receipt Intake -> Recipe Engine -> Follow-Up -> Planner

C) Foundation first; then all remaining units in parallel

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 3
**Ownership.** How should units be assigned to team members?

A) Record an owner (or pair) for each unit in `unit-of-work.md`; the team tells me the names in the answer below

B) Leave owners blank; the team assigns them at the next meeting and updates the document

C) Everyone works on every unit together in order (no per-unit owners)

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 4
**Shared contracts.** Domain models (`models.py`, `results.py`) and the `LLMClient` protocol are used by every unit. How should they be managed?

A) Foundation defines them first; later units may add new models, but changes to existing fields need a short note in the unit's Functional Design and agreement from the affected unit owners

B) Each unit defines the models it needs as it goes

C) Freeze them after Foundation; no changes without reopening Foundation

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 5
**Bundled data content.** Who creates `data/reference_recipes.json` (about 30 dishes per cuisine) and `data/dietary_terms.json` (terms per restriction, for example peanuts -> peanut oil, satay)?

A) The AI drafts both files during the Recipe Engine unit's Code Generation; the team reviews them, with special attention to the dietary terms

B) The team writes both files by hand before Recipe Engine Construction starts

C) The AI drafts `reference_recipes.json`; the team writes `dietary_terms.json` by hand because it is safety-related

D) Other (please describe after [Answer]: tag below)

[Answer]: C

## Question 6
**Integration checkpoints.** How should units be checked together?

A) After each unit, run the journey steps that unit enables (for example, after Recipe Engine, Journeys A and B up to Plan B), using the `FakeLLMClient`, and one manual run with the real API

B) Integrate only after all units are complete, then run Journeys A-D

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 7
**Receipt fixtures.** The 5-10 real receipts (Wegmans, Tops, Aldi, Walmart / Target, Asian grocery store) with card numbers and loyalty IDs blurred are needed for Receipt Intake testing. When and by whom?

A) Team members collect and blur them before Receipt Intake Construction begins; each person contributes 1-2 receipts and writes the expected-ingredients JSON for their own receipts

B) Collected during Receipt Intake Construction by the unit owner

C) Other (please describe after [Answer]: tag below)

[Answer]: A

---

## 4. Follow-Up Questions (Round 1)

Answers recorded: Q1 A (five units), Q2 A (Foundation, then Receipt Intake and Recipe Engine in parallel, then Follow-Up, then Planner), Q3 A, Q4 A, Q5 C, Q6 A, Q7 A. Two answers need more detail.

## Follow-Up Question 1 (from Question 3)
You chose **A) Record an owner (or pair) for each unit**, but no names were written. Please fill in the table below, then put `Done` after the `[Answer]:` tag. A person may own more than one unit. If you would rather assign owners later, choose B.

| Unit | Owner(s) |
|---|---|
| U1 Foundation | |
| U2 Receipt Intake | |
| U3 Recipe Engine | |
| U4 Follow-Up | |
| U5 Planner | |

A) Done - table filled in above

B) Change to Question 3 option B: leave owners blank; the team assigns them at the next meeting and updates `unit-of-work.md`

C) Other (please describe after [Answer]: tag below)

[Answer]: B (recorded from the team's chat reply on 2026-11-24): "Owners should be agreed by the whole team, not decided by one person at 3 AM. We will assign owners at our Thursday meeting, before Construction starts, and ask the agent to record them through the workflow then."

## Follow-Up Question 2 (from Question 5)
You chose **C**: the AI drafts `reference_recipes.json` and the team writes `dietary_terms.json` by hand. The Recipe Engine's dietary check depends on that file, so it needs a deadline. When should the team deliver it?

A) After U3 Recipe Engine Functional Design defines the file format, and before U3 Code Generation starts. Code Generation waits for the file.

B) During U3 Code Generation. The AI uses a small sample file (only for tests, clearly marked) until the team's file replaces it, and U3 is not marked complete until the team's file is in place.

C) Before Construction starts (the AI provides the expected format now in `unit-of-work.md`)

D) Other (please describe after [Answer]: tag below)

[Answer]: A (recorded from the team's chat reply on 2026-11-24): "The dietary check is safety-related, so we don't want code built against a placeholder file that might never get fully replaced. Waiting for Functional Design to define the format means we write the terms once, in the right shape. The team will write the file between Recipe Engine Functional Design and Code Generation, and code generation for the dietary check waits until it is reviewed."

---

## 5. Decisions Summary (for Plan Approval)

| Topic | Decision |
|---|---|
| Decomposition (Q1 A) | Five units in one app: U1 Foundation, U2 Receipt Intake, U3 Recipe Engine, U4 Follow-Up, U5 Planner (contents as in Section 1, Option A) |
| Build sequence (Q2 A) | U1 first; then U2 and U3 in parallel (U3 uses a sample confirmed list until U2 is ready); then U4; then U5 |
| Ownership (Q3 A -> Follow-Up 1 B) | Owners left blank in `unit-of-work.md`; the whole team assigns them at the Thursday meeting before Construction and records them through the workflow |
| Shared contracts (Q4 A) | U1 defines `models.py`, `results.py`, and the `LLMClient` protocol; later units may add models; changing existing fields needs a note in that unit's Functional Design and agreement from affected unit owners |
| Bundled data (Q5 C, Follow-Up 2 A) | AI drafts `data/reference_recipes.json` in U3 Code Generation for team review. The team hand-writes `data/dietary_terms.json` after U3 Functional Design defines its format; **no placeholder file is used**; Code Generation for the dietary check waits until the team's file is written and reviewed |
| Integration (Q6 A) | After each unit, run the journey steps it enables with `FakeLLMClient`, plus one manual run with the real API |
| Receipt fixtures (Q7 A) | Each team member collects and blurs 1-2 receipts and writes the expected-ingredients JSON for them, before U2 Construction begins |

---

## 6. [R2] Revision 2: Ingredient-Photo Recognition (2026-12-05)

**Basis**: requirements, stories, execution plan, and application design Revision 2 (all approved 2026-12-05). Unit questions were asked and answered in the change-request round: CR-Q17 A (U2 renamed Ingredient Intake and owns photos), CR-Q18 A (schedule re-planned from 2026-12-05; photo parts of U2 cut first), CR-Q19 A / CR-CQ2 A (owners: U1 Shuyi, U2 Rita, U3 uki, U4 quintus, U5 zhigu), CR-CQ1 (6 photo fixtures; collector still to be named), CR-CQ4 A (photo work is Should).

### 6.1 Revision Checklist

- [x] R2.1 Rename U2 to Ingredient Intake; add photo components, build order (receipt part, then photo part), cut point, prerequisites, definition of done
- [x] R2.2 Record owners in the unit summary; clear the owners gate
- [x] R2.3 Add US-UPL-04 and US-REV-04 to U2; totals 35 (U2: 9)
- [x] R2.4 Update integration checkpoints and journey-to-unit map for the renumbered Journey B (8 steps, starts from a fridge photo)
- [x] R2.5 Re-plan schedule from 2026-12-06 with U4 and U5 in parallel; U5 -> U4 dependency becomes integration-only; update build-sequence diagram (Mermaid checked: quoted labels, dotted links) and text alternative
- [x] R2.6 Add photo-fixture gate (collector open) and photo cut-decision gate
- [x] R2.7 Update file ownership (prompts, notices, shopping.py with parallel U4 / U5) and test folders (`u2_ingredient_intake/`, `fixtures/photos/`)
- [x] R2.8 Validate: every story assigned to exactly one unit; no dependency cycles; all components still owned

---

## 7. [R3] Revision 3: Photos Cut, Sequential Build, Deadline Re-plan (2026-12-14)

**Basis**: requirements, stories, and application design Revision 3 (for team review together with this revision). Unit questions were answered in `requirements/scope-cut-replan-questions.md`: R3-Q1 A (2 gates per unit), R3-Q2 A (one session, build order), R3-Q3 A (Shuyi approves), R3-Q4 A (schedule), R3-Q5 A (slip rule), R3-Q6 A (U2 Receipt Intake), R3-Q9 A (prototype deletion timing), R3-Q12 B (receipt fixtures), R3-Q13 B (dietary terms drafted by AI).

### 7.1 Revision Checklist

- [x] R3.1 Rename U2 to Receipt Intake; remove the photo part, photo components, photo prerequisite, and cut-point text; record the cut as applied
- [x] R3.2 Place Could items: icons (C-27) in U3 and U5; sample mode (C-28, US-TRU-04) in a U1 Could slot after U5
- [x] R3.3 Record which prototype parts each unit adapts and when prototype files are deleted (U1: assets restored, `app.py` replaced, pixel-art prompt and dish-photo screenshots deleted; U3: `kitchen.py`, `tests/test_prototype.py` deleted)
- [x] R3.4 Totals 34 active stories (U1 6, U2 7, U3 8, U4 9, U5 4); Journey B receipt version in checkpoints and the journey map
- [x] R3.5 Sequential build order U1 -> U2 -> U3 -> U4 -> U5 -> Could slot; update build-sequence Mermaid (quoted labels, dotted optional links) with text alternative; U5 -> U4 becomes a build dependency; U4 creates `shopping.py`
- [x] R3.6 Gates: receipt fixtures reduced and moved to U2 Gate 2; dietary terms drafted by AI then reviewed; photo gates removed; art credit and TA notice added
- [x] R3.7 File ownership: `infra/image_prep.py` assigned to U2 (corrects the R2 table, which listed all of `infra/` under U1 while the story map gave C-23 to U2); new files for C-27 and C-28; test folder `u2_receipt_intake/`
- [x] R3.8 Schedule to 2026-12-16 11:59 PM ET with 2 gates per unit and a 6 PM buffer; slip rule (reduce test depth, keep dietary, calorie-total, and blocking PBT tests)
- [x] R3.9 Validate: every active story in exactly one unit; no dependency cycles; all components owned
