# U2 Receipt Intake - NFR Requirements

**Stage**: CONSTRUCTION - NFR Requirements (minimal) | **Unit**: U2 Receipt Intake | **Date**: 2026-12-15
Maps the project NFRs (`requirements.md` NFR-1 to NFR-6) to checks for U2. U1's NR-1 to NR-14 (single client, retry, timeout, logging allow-list, test isolation) still apply and are not repeated.

| ID | Requirement for U2 | Source | How it is checked |
|---|---|---|---|
| NR-U2-1 | Receipts are read by Claude vision through `LLMClient` only; no OCR library, no other recognition service | NFR-1.4, NFR-1.6 | `tests/test_architecture.py` (U1) still passes; no new dependency |
| NR-U2-2 | Images: type and size checked by content; at most 40 megapixels; decompression bombs rejected; EXIF / GPS removed; long edge at most 1568 px; never written to disk | FR-2.1, FR-2.2, NFR-2.2 | TP-U2-8; example tests with a GPS-tagged JPEG, a 4000 px PNG, a 10 MB + 1 file, a text file renamed `.jpg`, a bomb-sized header |
| NR-U2-3 | No card number, masked card number, long account / loyalty number, or customer data appears in rows or on screen | FR-2.9, NFR-2.3 | Prompt test (instruction present); TP-U2-7; service test with a fake response containing `XXXXXXXXXXXX1234` and a 12-digit loyalty ID |
| NR-U2-4 | Receipt content is data, not instructions | NFR-2.4 | Prompt test: the system text states it; receipt content arrives only as the image |
| NR-U2-5 | Model output is validated against `ReceiptExtractionSchema` (field limits included) before use | NFR-2.5, FR-2.8 | Schema tests; service tests for invalid then valid, and invalid twice |
| NR-U2-6 | Logs for extraction carry only stage, step, timing, item and unclear counts, error kind | NFR-2.6 | Log capture test: no file name, receipt text or ingredient name in the log line |
| NR-U2-7 | At most 3 receipts and at most 2 calls per receipt (one validation retry), processed in upload order | NFR-3.2 | `FakeLLMClient.calls` length in service tests |
| NR-U2-8 | Visible progress while reading ("Reading receipt 2 of 3") | NFR-3.1, FR-10.3 | Service test of `on_progress` calls; AppTest shows the status |
| NR-U2-9 | A failed receipt or API error never loses the list or the uploaded images; retry re-runs only that receipt | FR-10.2, A-4 | Service and AppTest tests |
| NR-U2-10 | Unit tests never call the API; one manual `@pytest.mark.live` test reports the found percentage per fixture | NFR-5.3, NFR-5.6 | conftest socket guard (U1); live test excluded by default |
| NR-U2-11 | Pure functions (image preparation, schema validation, merge, duplicates, edits, confirmation, redaction) are unit tested; blocking PBT rules for TP-U2-1 to TP-U2-9 | NFR-5.4, NFR-6 (PBT-02, 03, 07, 08, 09) | `tests/test_u2_*.py`; generators in `tests/strategies.py` |
| NR-U2-12 | Coverage of non-UI code stays at 80% or more; ruff, ruff format and mypy strict pass | NFR-5.1, NFR-5.2 | Quality gate step in the code plan |
| NR-U2-13 | Plain-language English messages and explanations | NFR-4.1, NFR-4.2 | Prompt asks for plain explanations; messages in `frontend-components.md` |

## Not Applicable to U2

Scalability and availability (local single-user app); calorie and notice rules (U3); persistence (U2 writes no file).
