# U2 Receipt Intake - Code Summary

**Unit**: U2 Receipt Intake | **Stage**: Code Generation (Gate 2) | **Date**: 2026-12-15
**Plan**: `aidlc-docs/construction/plans/u2-receipt-intake-code-generation-plan.md` (15 steps, all done)

## 1. Files

| Area | Created | Changed (additive) |
|---|---|---|
| Domain | `src/receiptchef/domain/ingredients.py` | `domain/results.py` (`ImageExtraction.error_kind`, U2-D2) |
| Infrastructure | `src/receiptchef/infra/image_prep.py` | - |
| Services | `src/receiptchef/services/prompts.py` (receipt schema and prompt), `services/extraction_service.py` | `services/registry.py` (`Services.extraction`, `make_services`) |
| UI | `src/receiptchef/ui/widgets/ingredient_table.py` | `ui/pages/generator.py` (placeholder replaced), `ui/session.py` (`image_names`, `set_image_names`, `replace_image_name`), `app.py` (uses `make_services`) |
| Tests | `tests/test_u2_ingredients.py`, `test_u2_image_prep.py`, `test_u2_prompts.py`, `test_u2_extraction_service.py`, `test_u2_generator_page.py`, `test_u2_receipt_fixtures.py`, `test_u2_receipts_live.py` (live only), `tests/receipt_scoring.py` | `tests/strategies.py` (U2 generators), `test_session.py`, `test_models.py` |
| Fixtures | `tests/fixtures/receipts/wegmans-produce-long.expected.json`, `wegmans-candy-short.expected.json` (drafts, `reviewed_by: null`) | - |

`kitchen.py` and `tests/test_prototype.py` are untouched (U3 deletes them).

## 2. Interfaces for U3 and U4

- **Output of U2**: `SessionStore.confirmed_list() -> ConfirmedIngredientList | None` (names in table order). It is cleared by "Edit list", "Start over", a new extraction, and a successful replacement of a receipt.
- **Generator page**: `ui/pages/generator.py` `render(store, services)`. When the list is confirmed, the review section ends with the caption "Next: choose your recipe preferences."; U3 adds its sections after `_review_section` (shared-file rule: new sections only).
- **Services**: `Services.extraction` (`ReceiptExtractionService`); build all services with `make_services(llm)` (UI tests pass a `FakeLLMClient`).
- **UI-only state keys** in `st.session_state` start with `rc_ui_` (widget versions, one-shot messages); business state stays in `SessionStore` (`rc_` prefix).

## 3. Story Coverage

| Story | Where | Tests |
|---|---|---|
| US-UPL-01 | page upload section, `prepare_image` | `test_u2_image_prep.py`, page tests (4 files, rejected file) |
| US-UPL-02 | `ReceiptExtractionService.extract`, `merge_extractions` | service tests (order, progress, retry), Journey A |
| US-UPL-03 | `extract_one`, `merge_into`, problems section | service tests; page tests (not a receipt + replace, unavailable + try again) |
| US-REV-01 | warning lines with "Looks right", Review column | Journey A step 3; `apply_edits` tests |
| US-REV-02 | table, add box, duplicate boxes, limits | `test_u2_ingredients.py`; Journey A step 4; more-than-60 page test |
| US-REV-03 | confirm section, `confirm_check`, `to_confirmed` | TP-U2-5; Journey A step 5; no-food page test |
| US-TRU-02 | `prepare_image` (EXIF), `redact_numbers`, log counts only, memory only | GPS test, redaction tests, log test |

## 4. Results (Step 14, 2026-12-15)

| Check | Result |
|---|---|
| `uv run ruff check src tests` / `ruff format --check` | Pass |
| `uv run mypy src` (strict) | Pass, 29 files |
| `uv run pytest --cov` | 200 passed, 1 skipped (prototype test), 1 deselected (live); coverage 99.3% of non-UI code (target 80%); all new U2 modules 100% |
| PBT (Hypothesis, `ci` profile) | TP-U2-1 to TP-U2-10 pass |
| Headless `streamlit run src/receiptchef/app.py` | Health endpoint 200 |
| Integration checkpoint 2 (Journey A steps 2-5, Journey B steps 2-3) | `tests/test_u2_generator_page.py` with `FakeLLMClient`: pass |
| **Live receipt test** (NFR-5.6, `claude-sonnet-5-5`, one run) | `wegmans-candy-short.png`: 9/9 (100%), no leaks, no unexpected rows. `wegmans-produce-long.png`: 28/29 (97%), no leaks, 1 unexpected row; missing `ORTEGA WHL GRN TAC` (the model probably named it differently; the report now prints unmatched row names). **Overall 37/38 (97%)**. Both expected files are still drafts |

Not yet done: a manual click-through of the real app with a real receipt (the U2 integration checkpoint asks for one manual real-API run; the live test above covers the extraction call, the page flow is covered by AppTest). The third fixture (prototype Wegmans sample image, Q2 A) is not in the repository yet; the live test picks it up automatically once its image and expected file exist.

## 5. Decisions Taken During Code Generation

Documented in `functional-design/business-rules.md` Section 7 before the dependent code was written:

| ID | Decision |
|---|---|
| U2-D15 | Blank `unit` / `explanation` accepted and turned into `None`; a redacted name longer than 60 characters is cut to 60 |
| U2-D16 | "Looks right" button on each unclear warning line and an "Add an ingredient" box under the table; the table is redrawn under a versioned key after every change |

Smaller choices with no design impact: `make_services(llm)` helper in `services/registry.py`; `ingredient_table.render` takes a `key`; `render_read_only` shows the confirmed list; a text file uploaded as `.jpg` is reported as "not a JPEG, PNG or WebP image" (`unsupported_type`), a damaged image as "could not be opened" (`unreadable`). All recorded in `component-methods.md` Section 9.

**Requirements and stories impact (standing rule)**: none from code generation.
