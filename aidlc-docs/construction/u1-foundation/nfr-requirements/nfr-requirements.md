# U1 Foundation - NFR Requirements

**Unit**: U1 Foundation | **Depth**: Minimal (R3-Q1 A) | **Date**: 2026-12-14
Unit-level refinement of requirements NFR-1 to NFR-7. Nothing here changes a requirement; where a requirement is only refined, the source is named.

---

| ID | Requirement for U1 | Measure / check | Source |
|---|---|---|---|
| NR-1 | One model client module; only `infra/llm_client.py` imports `anthropic`; only `ui/` and `app.py` import `streamlit`; `domain/` imports no project layer above it | Import test (`tests/test_architecture.py`) walks `src/receiptchef` with `ast` | NFR-1.4, D-6, layer rule |
| NR-2 | One automatic retry for network errors, timeouts, rate limits and server errors; none for bad requests or a bad key | Unit test with a fake HTTP transport counts requests (2 for a 503, 1 for a 401) | FR-10.1, NFR-3.2 |
| NR-3 | Output cap 4,000 tokens per call | Unit test asserts the request's `max_tokens` | NFR-3.2 |
| NR-4 | Model `claude-sonnet-5-5` from `RECEIPTCHEF_MODEL`; effort from `RECEIPTCHEF_EFFORT` (default `low`) with adaptive thinking left at the model default | Settings tests | NFR-1.3, U1-D8 |
| NR-5 | Per-attempt timeout of 90 s (connect 10 s), so a stuck call ends within about 3 minutes including the retry | Client construction test | NFR-3.1 (best effort), FR-10.1 |
| NR-6 | API key only from `ANTHROPIC_API_KEY` / `.env`; never shown, logged, or put in a result | Tests: settings `repr`, log capture with a fake key, every `LLMResponse` from TP-5 | NFR-2.1, NFR-2.6 |
| NR-7 | Log only allow-listed fields to standard error; no log files | Tests on `log_event` (BR-E4) | NFR-2.6, NFR-1.7 |
| NR-8 | The preferences JSON is the only file the app writes; it lives in git-ignored `.receiptchef/`; writes are atomic | Tests with `tmp_path`; `.gitignore` check | NFR-1.7, NFR-2.7 |
| NR-9 | Every model output is validated by Pydantic before use | Client tests with invalid JSON / wrong shape | NFR-2.5 |
| NR-10 | Unit tests make no real API calls (`FakeLLMClient`; HTTP transport faked for the client's own tests); a socket guard fails any test that opens a network connection | `tests/conftest.py` guard | NFR-5.3 |
| NR-11 | Coverage of at least 80% of lines in `src/receiptchef/` excluding `ui/` and `app.py`, enforced with `--cov-fail-under=80` | `pytest --cov` | NFR-5.1 |
| NR-12 | ruff (lint and format) and mypy (strict, Pydantic plugin) pass with no errors | `uv run ruff check`, `uv run ruff format --check`, `uv run mypy src` | NFR-5.2 |
| NR-13 | Hypothesis is the PBT framework; properties TP-1 to TP-6; shrinking left on; CI profile is derandomized and prints the reproduction blob | `tests/conftest.py` profiles | NFR-6.1, NFR-6.2, PBT-08, PBT-09 |
| NR-14 | Runs locally with `uv run streamlit run src/receiptchef/app.py` | Integration checkpoint 1 | NFR-7.1 |

## Not Applicable to U1

- Performance targets: none for the MVP (NFR-3.1).
- Security Baseline and Resiliency Baseline extensions: disabled (`aidlc-state.md` Extension Configuration).
- Scalability and availability: local single-user app (NFR-7.1).
