# U1 Foundation - Code Generation Plan

**Stage**: CONSTRUCTION - Code Generation, Part 1 (Planning) | **Unit**: U1 Foundation | **Date**: 2026-12-14
**This plan is the single source of truth for U1 Code Generation (Gate 2).** Application code goes in the workspace root (`src/receiptchef/`, `tests/`); only markdown summaries go in `aidlc-docs/construction/u1-foundation/code/`.

## Unit Context

- **Stories**: US-ONB-01, US-ONB-02 (persistence, corrupt file; FR-1.7 enforcement is U3 to U5), US-ONB-03 (regenerate offer is U3), US-TRU-01, US-ERR-01 (client retry, progress and error widgets; each unit wires them to its calls). US-TRU-04 is the later Could slot, not this plan.
- **Dependencies**: none on other units. Provides models, results, `LLMClient` + `FakeLLMClient`, SessionStore, PreferencesStore, `log_event`, notices, data loader helper, base Hypothesis strategies (`unit-of-work.md` U1).
- **Design**: `aidlc-docs/construction/u1-foundation/` (functional-design, nfr-requirements, nfr-design). Decisions U1-D1 to U1-D17; Q1 (refusal fallback) as answered at Gate 1.
- **Data owned**: the preferences JSON file only (no database, NFR-1.6).
- **Rule during generation (standing rule)**: any design decision taken while coding is first written into the U1 design files (and `component-methods.md` if a method changes), with a requirements / stories impact check, before the code that depends on it.

## Steps

### Project setup
- [x] **Step 1 - Prototype handling** (D-15): restore `src/receiptchef/assets/` from `e797206`; delete the 13 `.png` icons, `src/receiptchef/prompts/dish-pixel-art.md`, and the 3 dish-photo screenshots; leave `kitchen.py` and `tests/test_prototype.py` for U2 / U3 (U1-D17).
- [x] **Step 2 - Project configuration**: extend `pyproject.toml` (build backend, `anthropic>=0.125,<1`, dev group, pytest / coverage / ruff / mypy settings per `tech-stack-decisions.md`); `uv lock`; `uv sync`; add `.receiptchef/` to `.gitignore`; create `.env.example` (BR-C3). Stories: US-TRU-01 Scenario 3.
- [x] **Step 3 - Package skeleton**: `__init__.py` files for `receiptchef`, `domain`, `infra`, `services`, `ui`, `ui/pages`, `ui/widgets`, `tests/fakes`.

### Domain (business logic)
- [x] **Step 4 - `domain/models.py`**: all initial models (domain-entities Section 1) incl. `PromptParts`, `PromptMessage`, `PreparedImage`, `ErrorKind`, `DietaryPreferences` validators (BR-P2 to BR-P4), `make_preferences(...)` helper. Stories: US-ONB-01.
- [x] **Step 5 - `domain/results.py`**: result objects, generic `LLMResponse[M]` with the BR-L4 validator and `ok()` / `unavailable()` / `invalid()` constructors.
- [x] **Step 6 - Domain tests**: `tests/strategies.py` (initial strategies, PBT-07); `tests/test_models.py` (TP-2 round-trips, TP-4, TP-6, field limits).

### Infrastructure
- [x] **Step 7 - `infra/config.py`**: `Settings`, `load_settings()` (BR-C1, U1-D6 to D9). Tests: `tests/test_config.py`.
- [x] **Step 8 - `infra/logging_setup.py`**: `configure_logging`, `log_event` (BR-E4, BR-E5). Tests: `tests/test_logging.py` (allow-list, rejection, key never logged).
- [x] **Step 9 - `infra/preferences_store.py`**: `PreferencesStore` with atomic save, load, clear (BR-P5, BR-P6, BR-P8, P-6). Tests: `tests/test_preferences_store.py` (TP-1, TP-3, missing / corrupt / version cases, clear when absent). Stories: US-ONB-02 Scenarios 1 and 4, US-ONB-03 Scenario 2.
- [x] **Step 10 - `infra/data_loader.py`**: `load_json_model(path, model)` raising a typed `DataFileError`. Tests: `tests/test_data_loader.py`.
- [x] **Step 11 - `infra/llm_client.py`**: `LLMClient` protocol; `AnthropicLLMClient` (P-1 to P-4, Q1 answer). Tests: `tests/test_llm_client.py` with `httpx.MockTransport`: success, 503 then success (2 requests), 503 twice (`server`), 429 (`rate_limit`), timeout, connection error, 401 (1 request, `auth`), invalid JSON (`validation`), `max_tokens`, `refusal`, request has `max_tokens=4000` and the model and effort, vision request has the image block, TP-5 (no message text in results), log line has no prompt text. Stories: US-ERR-01 Scenario 2.
- [x] **Step 12 - Test support**: `tests/fakes/fake_llm_client.py` (`FakeLLMClient`, `calls` list); `tests/conftest.py` (env isolation, socket guard, Hypothesis profiles, P-8); `tests/test_fake_llm_client.py`; `tests/test_architecture.py` (NR-1 import rules).

### Services and UI
- [x] **Step 13 - `services/registry.py`**: `Services` dataclass (U1-D13).
- [x] **Step 14 - `ui/session.py`**: SessionStore (domain-entities Section 3, U1-D10). Tests: `tests/test_session.py` with a plain dict standing in for `st.session_state`.
- [x] **Step 15 - Widgets**: `ui/widgets/banner.py` (U1-D16), `notices.py` (U1-D12 texts), `dietary_form.py` (U1-D14). Stories: US-ERR-01 Scenarios 1 and 3, FR-1.9.
- [x] **Step 16 - Pages**: `ui/pages/onboarding.py`, `settings.py`, placeholder `generator.py` and `planner.py`. Stories: US-ONB-01, US-ONB-03.
- [x] **Step 17 - `app.py`**: replace the prototype; `main()` routing (BR-S1 to BR-S5); cached `build_services`. Stories: US-TRU-01 Scenario 1, US-ONB-02 Scenario 1 and 4.
- [x] **Step 18 - UI smoke tests** (`AppTest`, U1-D15): `tests/test_app_smoke.py` - no key shows setup message; first launch shows onboarding; Save / I have none / Skip then rerun shows main pages; corrupt file shows the message; Settings clear with confirmation returns to onboarding. (Integration checkpoint 1.)

### Verification and documentation
- [x] **Step 19 - Quality gates**: `uv run ruff check`, `uv run ruff format --check`, `uv run mypy src`, `uv run pytest` (coverage >= 80%, Hypothesis `ci` profile); start the app with `uv run streamlit run src/receiptchef/app.py` headless and confirm it serves (NR-14). Fix and re-run until green; report any remaining failure plainly.
- [x] **Step 20 - Code summary**: `aidlc-docs/construction/u1-foundation/code/code-summary.md` (files, public interfaces for U2 to U5, test results, decisions taken during coding).
- [x] **Step 21 - README**: update "Run the app" if setup commands changed (dev tools, tests).

## Estimated Scope

21 steps; about 20 source files and 12 test files. Target: Dec 14 evening (`unit-of-work.md` Section 7).
