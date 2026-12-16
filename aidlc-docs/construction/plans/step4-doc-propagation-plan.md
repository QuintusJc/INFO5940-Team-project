# Step 4 - Final Design Review and Back-Propagation Plan

**Status**: Approved by the team 2026-12-16 (Q1 A, Q2 A, Q3 A, Q4 A). Complete. Checkpoint 2 approved 2026-12-16; committed and pushed to main.
**Request**: course Step 4 - review each unit's final design files and propagate changes back up the chain to requirements and user stories; update `vision.md` and `technical-environment.md` where scope or technology changed.
**Scope rule**: documents only. No file under `src/`, `tests/`, `data/`, `pyproject.toml` or `uv.lock` is changed.
**Standing rules applied**: every document edit gets a "requirements/stories impact: yes/no" check, and any impact is shown to the team before it is written; after final approval, commit and push everything to `main`.

---

## Chain and order

Changes flow upward, one level at a time, so each level is checked against the one below it:

```text
code (read only)
  -> unit design files (U1, U2, U3, U4, U5, U1 sample mode)
  -> application design (components, methods, services, units)
  -> requirements.md
  -> stories.md
  -> vision.md and technical-environment.md (team input documents)
```

## Steps

### Part A - Review and register (no edits to approved documents yet)

- [x] **A1. Log and track**: log this request in `audit.md`; add a "Step 4" section to `aidlc-state.md`.
- [x] **A2. Per-unit review**: for each unit (U1 Foundation, U2 Receipt Intake, U3 Recipe Engine, U4 Follow-Up, U5 Planner, U1 sample mode), read its 8 design files and code summary. Focus on:
  - decisions taken during Code Generation (U1-D18 to D23, U2-D15 and D16, U3-D17 to D24, U4-D13 to D15, U5 and sample-mode decisions)
  - known limitations and deferrals (BR-L4 store hint, NFR-5.7 calorie spot check, manual click-through)
  - file, class and function names in the design that no longer match the code (checked by reading the code, not changing it)
- [x] **A3. Check the application design** (`components.md`, `component-methods.md`, `services.md`, `component-dependency.md`, `unit-of-work*.md`) against the unit designs.
- [x] **A4. Write the propagation register** `aidlc-docs/construction/step4-propagation-register.md`: one row per finding with source, what changed, and the proposed edit for each level (application design / requirements / stories / vision / technical environment), or "no impact" with the reason.
- [x] **A5. Checkpoint 1 - STOP** (reached 2026-12-16; awaiting approval): show the team every proposed `requirements.md` and `stories.md` change (standing rule) and the full register. Continue only after approval.

### Part B - Apply approved changes, bottom to top

- [x] **B1. Unit design files**: fix only stale names or cross-references found in A2 (decisions are already recorded there).
- [x] **B2. Application design**: apply register rows (for example `kitchen.py` removed, `services/registry.py`, `infra/logging_setup.py`, `infra/sample_llm_client.py`, `assets/` and `.streamlit/config.toml` theme, final test layout).
- [x] **B3. `requirements.md`**: apply approved rows, marked **[S4]**, old text in ~~strikethrough~~ (same style as R3 and B&T); add a Step 4 revision note and change summary; correct the stale header ("Revision 3 for team review", which was approved 2026-12-14).
- [x] **B4. `stories.md`**: apply approved rows, marked **[S4]**; confirm the active story count (34) and traceability links still hold.
- [x] **B5. `vision.md`** (planned edits):
  - Section 1: model `claude-sonnet-5-5` (changeable with `RECEIPTCHEF_MODEL`); local Streamlit app
  - Section 2.2: keep the photo-cut note; Generator starts from 1 to 3 receipts, other items added by hand
  - new short subsection: **sample mode (Could)**, a demo of Journey A from recorded responses, no API key or network needed
  - new short subsection or note: **ingredient icons**, static pixel art by Hefeng Zhang (no generated images)
  - prototype: built before Construction, kept as reference on `prototype/reference-snapshot`; replaced by the new app; its dish-photo mode and dish-image prompt are not in the app
  - Section 3 out of scope: add "generated images of any kind" wording to match NFR-1.6 if needed
  - Section 4 open questions: mark each one answered, with a one-line answer and the requirement it became (for example receipt formats: Wegmans for the MVP; images kept in memory only)
- [x] **B6. `technical-environment.md`** (planned edits):
  - versions: **Python 3.12+** (`requires-python >=3.12`, ruff target py312; team environment runs Python 3.14.2); **uv 0.13.13** with `uv.lock`; `anthropic` 0.125.0 (`>=0.125,<1`); `streamlit` 1.68.0 (`>=1.68,<2`); Pydantic v2, Pillow, python-dotenv
  - Claude: `claude-sonnet-5-5` default from `infra/config.py`, `RECEIPTCHEF_MODEL` override, `RECEIPTCHEF_DOTENV_PATH`; SDK call is `beta.messages.create` with `transform_schema` plus own Pydantic validation (U1-D21); `anthropic`/`httpx`/`httpcore` logs capped at WARNING (U1-D23)
  - apply proposals **C-23 to C-27** in their final form (sample client, no image generation but static icons allowed, 3 Wegmans receipt fixtures, bundled data and `data/sample/`, scope wording) and mark them applied in `technical-environment-proposed-changes.md`
  - package layout tree and test layout updated to match the repository
  - calorie spot check (`scripts/check_calories.py`) marked deferred (NFR-5.7); Ollama backup kept as an untested fallback
  - example code: check each snippet against the real code; fix names, or label the snippet "illustrative"
  - ingredient art credit (Hefeng Zhang) next to the assets entry
- [x] **B7. `README.md`** (only if Q2 = A): the prototype sentence still says its parts "are being adapted"; change to past tense and point to the final app.
- [x] **B8. Consistency sweep**: search all documents for stale terms (ingredient photo as in scope, `kitchen.py`, `tests/u1_foundation/`, `scripts/check_calories.py`, "being adapted", 5-10 receipts) and fix or mark each.

### Part C - Verify and close

- [x] **C1. Checks**: `git diff --stat` shows only `.md` files outside `src/`, `tests/`, `data/`; Mermaid and ASCII diagrams that were touched are validated; the unit test suite still passes (expected 422 passed, 4 live deselected) as a no-code-change check.
- [x] **C2. Records**: update `aidlc-state.md`, this plan's checkboxes, `build-and-test-summary.md` (if a link is needed), and `audit.md`.
- [x] **C3. Checkpoint 2 - STOP** (approved 2026-12-16; committed and pushed to main): present the summary, with the requirements/stories impact list. After approval, commit and push to `main` (team git rule).

---

## Questions

Please answer each question by putting the letter after `[Answer]:`.

### Q1. How should requirement and story changes found in the review be applied?
A) Mark each one **[S4]** with old text in strikethrough, after the team approves them at Checkpoint 1 (Recommended; same style as R3 and B&T)
B) Only list them in the register; the team edits `requirements.md` and `stories.md` itself
C) Apply them without a checkpoint and show them at the end
X) Other (please describe after the [Answer]: tag below)

[Answer]: A - mark changes [S4] after the team approves them at Checkpoint 1

### Q2. Should `README.md` also be updated where it describes the prototype as "being adapted"?
A) Yes, the prototype sentence only (Recommended)
B) No, leave `README.md` unchanged
X) Other (please describe after the [Answer]: tag below)

[Answer]: A - yes, fix only that README sentence

### Q3. How should the Python version be stated in `technical-environment.md`?
A) "Python 3.12+ (minimum in `pyproject.toml`); the team environment runs Python 3.14.2" (Recommended)
B) "Python 3.14" only
X) Other (please describe after the [Answer]: tag below)

[Answer]: A - '3.12+ minimum; the team environment runs 3.14.2'

### Q4. Should vision.md's Open Questions section stay?
A) Keep each question and add its answer and the requirement it became (Recommended; keeps the history)
B) Replace the section with a short "Decisions" list
X) Other (please describe after the [Answer]: tag below)

[Answer]: A - keep each open question and add its answer
