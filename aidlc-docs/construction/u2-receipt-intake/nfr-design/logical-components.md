# U2 Receipt Intake - Logical Components

**Stage**: CONSTRUCTION - NFR Design (minimal) | **Unit**: U2 Receipt Intake | **Date**: 2026-12-15

## 1. Files Created or Changed by U2

| File | Component | New / changed | Contents |
|---|---|---|---|
| `src/receiptchef/infra/image_prep.py` | C-23 | New (U2 owns) | `prepare_image(data) -> PrepareResult` (PU2-1) |
| `src/receiptchef/services/prompts.py` | C-12 | New (U3 owns, U2 adds first) | `receipt_extraction_prompt()`, `ReceiptLineSchema`, `ReceiptExtractionSchema` |
| `src/receiptchef/services/extraction_service.py` | C-08 | New | `ReceiptExtractionService(llm)`: `extract`, `extract_one`, `merge_into` |
| `src/receiptchef/domain/ingredients.py` | C-15 | New | `normalize_name`, `format_on_receipt`, `redact_numbers`, `merge_extractions`, `add_extraction`, `resolve_duplicate`, `apply_edits`, `pending_review_count`, `confirm_check`, `to_confirmed`, `EditOutcome`, `TableRow` |
| `src/receiptchef/domain/results.py` | C-14 | Changed (additive) | `ImageExtraction.error_kind` (U2-D2) |
| `src/receiptchef/services/registry.py` | - | Changed (additive) | `Services.extraction: ReceiptExtractionService` |
| `src/receiptchef/app.py` | C-01 | Changed (one line in `build_services`) | Builds the extraction service |
| `src/receiptchef/ui/session.py` | C-07 | Changed (additive) | `image_names`, `set_image_names`, `replace_image_name` |
| `src/receiptchef/ui/widgets/ingredient_table.py` | C-06 | New | `render(rows) -> list[TableRow]` |
| `src/receiptchef/ui/pages/generator.py` | C-03 | Replaced (placeholder body) | Upload, extract, problems, review, confirm sections |
| `tests/strategies.py` | T-02 | Changed (additive) | U2 generators |
| `tests/receipt_scoring.py` | test support | New | `ExpectedReceipt`, `score`, `ReceiptScore` |
| `tests/test_u2_*.py` | tests | New | See tech-stack-decisions Section 3 |
| `tests/fixtures/receipts/*.expected.json` | fixtures | New (drafts for team review) | 2 now; the 3rd when its image arrives |

`kitchen.py` and `tests/test_prototype.py` are left for U3 to delete (U1-D17); U2 does not import them.

## 2. Dependencies Between U2 Components

```text
ui/pages/generator.py
  +-- ui/widgets/ingredient_table.py --> domain/ingredients.py (TableRow)
  +-- ui/session.py, ui/widgets/notices.py (U1)
  +-- infra/image_prep.py
  +-- services/extraction_service.py
        +-- services/prompts.py
        +-- domain/ingredients.py --> domain/models.py, domain/results.py (U1)
        +-- infra/llm_client.py (LLMClient protocol, U1)
        +-- infra/logging_setup.py (U1)
```

Text alternative: the page uses the table widget, session, notices, image preparation and the extraction service. The service uses the prompts module, the ingredient domain functions, the LLM client protocol and logging. Domain code imports only the shared models. Infrastructure imports no service or UI code (layer rule checked by `tests/test_architecture.py`).
