# U2 Receipt Intake - Code Generation Plan

**Stage**: CONSTRUCTION - Code Generation, Part 1 (Planning) | **Unit**: U2 Receipt Intake | **Date**: 2026-12-15
**This plan is the single source of truth for U2 Code Generation (Gate 2).** Application code goes in the workspace root (`src/receiptchef/`, `tests/`); only markdown summaries go in `aidlc-docs/construction/u2-receipt-intake/code/`.

## Unit Context

- **Stories**: US-UPL-01, US-UPL-02, US-UPL-03, US-REV-01, US-REV-02, US-REV-03, US-TRU-02 (receipt scenarios only; photo scenarios cut).
- **Dependencies**: U1 only (models, results, `LLMClient`, `FakeLLMClient`, SessionStore, notices, logging, strategies). Provides `ConfirmedIngredientList` in the session and the Generator page skeleton to U3 and U4.
- **Design**: `aidlc-docs/construction/u2-receipt-intake/` (functional-design, nfr-requirements, nfr-design). Decisions U2-D1 to U2-D14; Q1 and Q2 as answered at Gate 1.
- **Data owned**: none persisted (images in memory only).
- **Rule during generation (standing rule)**: any design decision taken while coding is first written into the U2 design files (and `component-methods.md` if a method changes), with a requirements / stories impact check, before the code that depends on it.

## Steps

### Domain
- [ ] **Step 1 - Shared contract additions**: `ImageExtraction.error_kind` (U2-D2) in `domain/results.py`; `SessionStore.image_names` / `set_image_names` / `replace_image_name` in `ui/session.py`; tests added to `tests/test_session.py` and `tests/test_models.py`.
- [ ] **Step 2 - `domain/ingredients.py`**: `normalize_name`, `format_on_receipt`, `redact_numbers`, `merge_extractions`, `add_extraction`, `resolve_duplicate`, `apply_edits`, `pending_review_count`, `confirm_check`, `to_confirmed`, `TableRow`, `EditOutcome`, `ConfirmationBlockedError` (BR-V, BR-D, BR-R, BR-K). Stories: US-UPL-02 Scenarios 2-3, US-REV-01 Scenario 3, US-REV-02, US-REV-03.
- [ ] **Step 3 - Domain tests**: U2 generators in `tests/strategies.py` (PBT-07); `tests/test_u2_ingredients.py` with TP-U2-1 to TP-U2-7 and TP-U2-10 plus examples (On receipt format, merge join text, 60-row and 60-character limits, blocked reasons, Journey A eggs duplicate across 2 receipts).

### Infrastructure
- [ ] **Step 4 - `infra/image_prep.py`**: `prepare_image(data)` (BR-I2 to BR-I4, PU2-1). Adapted from the prototype `prepare_image`.
- [ ] **Step 5 - Image tests**: `tests/test_u2_image_prep.py`: TP-U2-8; GPS EXIF removed; rotated EXIF applied; 4000 px shrunk to 1568; small image not enlarged; PNG with alpha; WebP; 10 MB + 1 byte; text bytes; over 40 MP header. Stories: US-UPL-01 Scenarios 3-4, US-TRU-02 Scenario 1.

### Services
- [ ] **Step 6 - `services/prompts.py`**: `ReceiptLineSchema`, `ReceiptExtractionSchema`, `receipt_extraction_prompt()` (BR-X2, BR-X6, BR-X7; Q1 answer). Tests `tests/test_u2_prompts.py`: TP-U2-9 (schema round-trip), field limits, the prompt states the food rule, data-not-instructions and no payment / personal data; the schema passes `anthropic.transform_schema`.
- [ ] **Step 7 - `services/extraction_service.py`**: `ReceiptExtractionService` (`extract`, `extract_one`, `merge_into`; BR-X1 to BR-X5, BR-X8, BR-V1, BR-V2, PU2-2, PU2-3). Add `extraction` to `Services` and build it in `app.py`.
- [ ] **Step 8 - Service tests** `tests/test_u2_extraction_service.py` with `FakeLLMClient`: 3 receipts in order with progress (1,3), (2,3), (3,3); invalid then valid (2 calls); invalid twice; unavailable not retried (1 call); `other` -> `not_a_receipt`; empty -> `unreadable`; middle receipt fails, others kept (US-UPL-03 Scenario 1); masked card and loyalty number redacted; log line has counts and no text; `merge_into` keeps edited rows. Stories: US-UPL-02 Scenarios 1 and 4, US-UPL-03, US-TRU-02 Scenarios 2 and 4.

### UI
- [ ] **Step 9 - `ui/widgets/ingredient_table.py`**: `render(rows) -> list[TableRow]` (frontend-components Section 2).
- [ ] **Step 10 - `ui/pages/generator.py`**: upload, extract with progress, per-receipt problems with retry and replace, review with warnings and duplicate boxes, confirm / edit list / start over (frontend-components Sections 1, 3, 4). Stories: all U2 stories.
- [ ] **Step 11 - UI tests** `tests/test_u2_generator_page.py` (`AppTest`, `FakeLLMClient` injected through the services builder): Journey A steps 2-5 (3 receipts, `GRN ONION BCH` highlighted and resolved, eggs merged, rice and soy sauce added, confirmed); Journey B steps 2-3 (1 receipt with peanuts kept and confirmed); 4 files -> limit message; failed receipt message and replacement; confirm blocked messages; more than 60 rows blocked. (Integration checkpoint 2.)

### Fixtures and live test
- [ ] **Step 12 - Fixture support**: `tests/receipt_scoring.py` (`ExpectedReceipt`, `score`, `ReceiptScore`); `tests/test_u2_receipt_fixtures.py`: every `*.expected.json` validates and its image exists (PU2-6), TP-U2-9 for `ExpectedReceipt`, scoring examples (preferred term wins, one row per item, leaks, unexpected rows).
- [ ] **Step 13 - Live test** `tests/test_u2_receipts_live.py` (`@pytest.mark.live`, NFR-5.6): report per fixture and overall; skips images without an expected file. Run once manually after Gate 2 code is ready (needs the API key; one call per fixture, up to 2 with a retry) and record the report in the code summary.

### Verification and documentation
- [ ] **Step 14 - Quality gates**: `uv run ruff check src tests`, `uv run ruff format --check src tests`, `uv run mypy src`, `uv run pytest` (coverage >= 80%, Hypothesis `ci` profile); headless app start. Fix and re-run until green; report any remaining failure plainly.
- [ ] **Step 15 - Code summary**: `aidlc-docs/construction/u2-receipt-intake/code/code-summary.md` (files, interfaces for U3 / U4, test and live results, decisions taken during coding); mark the U2 stories done in this plan's context; update `component-methods.md` if any signature changed.

## Estimated Scope

15 steps; about 6 new source files, 4 changed source files, 7 test files, 1 test helper. Target: Dec 15 morning (`unit-of-work.md` Section 7); Gate 2 after the third fixture or with the two available (the live test runs on every fixture that has an expected file).
