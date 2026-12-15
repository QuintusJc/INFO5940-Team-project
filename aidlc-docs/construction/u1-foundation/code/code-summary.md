# U1 Foundation - Code Summary

**Unit**: U1 Foundation | **Stage**: Code Generation (Gate 2) | **Date**: 2026-12-14
**Plan**: `aidlc-docs/construction/plans/u1-foundation-code-generation-plan.md` (21 steps, all done)

## 1. Files

| Area | Files |
|---|---|
| Domain | `src/receiptchef/domain/models.py`, `results.py` |
| Infrastructure | `src/receiptchef/infra/config.py`, `llm_client.py`, `preferences_store.py`, `data_loader.py`, `logging_setup.py` |
| Services | `src/receiptchef/services/registry.py` |
| UI | `src/receiptchef/app.py` (replaces the prototype); `ui/session.py`; `ui/pages/onboarding.py`, `settings.py`, `generator.py` (placeholder), `planner.py` (placeholder); `ui/widgets/banner.py`, `notices.py`, `dietary_form.py` |
| Tests | `tests/conftest.py`, `strategies.py`, `fakes/fake_llm_client.py`; `test_models.py`, `test_config.py`, `test_logging.py`, `test_preferences_store.py`, `test_data_loader.py`, `test_llm_client.py`, `test_fake_llm_client.py`, `test_architecture.py`, `test_session.py`, `test_app_smoke.py` |
| Project | `pyproject.toml` (deps, dev group, tool settings), `uv.lock`, `.env.example`, `.gitignore` (`.receiptchef/`), `README.md` (developer checks) |
| Prototype handling | Assets restored from `e797206` (13 new `.webp` icons, catalog, banner files); 13 `.png` icons, `prompts/dish-pixel-art.md` and 3 dish-photo screenshots deleted; `kitchen.py` kept for U2/U3; `tests/test_prototype.py` skipped (U1-D17) |

## 2. Interfaces for U2 to U5

- **Models and results**: `receiptchef.domain.models` (all shared models, `PromptParts`, `PromptMessage`, `PreparedImage`, `ErrorKind`, `make_preferences`, `DIETARY_LABELS`, length limits), `receiptchef.domain.results` (`LLMResponse.ok / unavailable / invalid`, `PipelineResult.error_kind`, ...).
- **Model calls**: `LLMClient` protocol (`vision_json(prompt, image, schema)`, `text_json(prompt, schema)`); `Services.llm_client`. Output schemas are any Pydantic model; the request uses `anthropic.transform_schema(schema)`.
- **Tests**: `FakeLLMClient(responses)` with `.calls`, `.prompts`, `.images`; strategies in `tests/strategies.py`; the conftest isolates env vars and blocks sockets (mark real-API tests `@pytest.mark.live`).
- **UI**: `SessionStore()` (st.session_state) or `SessionStore(dict)` in tests; `notices.progress(label)`, `notices.model_error(kind, key=...) -> bool`, `allergen_notice()`, `calorie_notice()`; `render_banner()`; Generator / Planner page modules keep the signature `render(store, services)`.
- **Logging**: `log_event(stage, step, duration_ms, ...)` with identifier-only stage / step names.

## 3. Results (Step 19, 2026-12-14)

| Check | Result |
|---|---|
| `uv run ruff check src tests` / `ruff format --check` | Pass |
| `uv run mypy src` (strict) | Pass, 24 files |
| `uv run pytest --cov` | 116 passed, 1 skipped (prototype test); coverage 98.8% of non-UI code (target 80%) |
| PBT (Hypothesis, `ci` profile) | TP-1 to TP-6 pass |
| Headless start `streamlit run src/receiptchef/app.py` | Health endpoint 200; `AppTest` with the real project `.env` shows onboarding without exceptions and writes no file |
| Integration checkpoint 1 (`unit-of-work.md` Section 5) | Covered by `tests/test_app_smoke.py`: setup message without key; onboarding save / none / skip and reload; corrupt file; Settings edit (with old-plan note) and clear with confirmation |

Not run: a live API call (none is needed by U1; the first live test is U2's receipt test, NFR-5.6).

## 4. Decisions Taken During Code Generation

Documented in `functional-design/business-rules.md` Section 6 before the dependent code was written:

| ID | Decision |
|---|---|
| U1-D18 | `kitchen.py` and the prototype test are excluded from coverage, ruff and mypy until U3 deletes them |
| U1-D19 | `PipelineResult.error_kind`; empty defaults |
| U1-D20 | `RECEIPTCHEF_DOTENV_PATH` override; environment wins over `.env` |
| U1-D21 | `beta.messages.create` + `transform_schema` + own validation instead of `beta.messages.parse`, so `max_tokens` and `refusal` are reported correctly |
| U1-D22 | The client logs `stage=llm`; the `LLMClient` protocol is unchanged |
| U1-D23 | `anthropic` / `httpx` / `httpcore` loggers capped at WARNING: a test showed SDK DEBUG logs contain full request bodies (NFR-2.6) |

Smaller UI choices with no design impact: `onboarding.render` takes `corrupt: bool`; `dietary_form.render` takes `offer_none_and_skip`; `notices.model_error` takes an optional button `key`; Settings lists preferences in checklist order; ruff ignores UP046/UP047 to keep `TypeVar` generics as in the design.

**Requirements and stories impact (standing rule)**: none from code generation. (NFR-1.3 note came from Q1 at Gate 1.)
