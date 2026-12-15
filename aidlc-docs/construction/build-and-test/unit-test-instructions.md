# Unit Test Execution

**Stage**: CONSTRUCTION - Build and Test | **Date**: 2026-12-15

Unit tests never call the real API (NFR-5.3): `tests/conftest.py` blocks network connections, hides the real `.env`, and points the preferences file at a temporary folder. The model is replaced by `FakeLLMClient` (recorded responses). `pyproject.toml` deselects tests marked `live` by default.

## Run Unit Tests

### 1. Run all unit tests with coverage

```bash
uv run pytest --cov --cov-report=term
```

Coverage counts `src/receiptchef/` and leaves out the Streamlit UI files (`ui/*`, `app.py`), as NFR-5.1 says. The run fails if coverage drops below 80%.

### 2. Run the property-based tests with random examples (optional)

The default Hypothesis profile `ci` is derandomized (same examples each run, PBT-08). To try new random examples:

```bash
HYPOTHESIS_PROFILE=dev uv run pytest $(grep -l "from hypothesis import" tests/test_*.py)
```

A failure prints a `@reproduce_failure` line; paste it above the test to replay that exact case.

### 3. Review the results

- **Expected**: 421 passed, 4 deselected (the live tests), 0 failed.
- **Coverage**: at least 80% required; 99% at this stage.
- **Report**: printed to the terminal. Add `--cov-report=html` for `htmlcov/index.html` (git-ignored).
- **Slowest tests**: add `--durations=10`. The slowest are property-based tests (about 10 s at most).

### 4. Fix failing tests

1. Read the failing test name and assertion in the terminal output.
2. Run just that test: `uv run pytest tests/<file>.py::<test_name> -x -vv`.
3. Fix the code (or the test, if the design changed; record the decision in the design files first, per the standing rule).
4. Run the whole suite again until it passes.

## What the suite covers

| Area | Test files |
|---|---|
| U1 Foundation (config, models, logging, LLM client and retry, preferences store, session, app shell) | `test_config.py`, `test_models.py`, `test_logging.py`, `test_llm_client.py`, `test_fake_llm_client.py`, `test_preferences_store.py`, `test_session.py`, `test_data_loader.py`, `test_app_smoke.py`, `test_architecture.py` |
| U1 Could slot (sample mode) | `test_u1_sample_client.py`, `test_u1_sample_mode.py` |
| U2 Receipt Intake | `test_u2_*.py` (live file excluded) |
| U3 Recipe Engine (dietary safety, calorie totals, checks, reference search, pipeline) | `test_u3_*.py` (live file excluded) |
| U4 Follow-Up | `test_u4_*.py` (live file excluded) |
| U5 Planner (shopping list) | `test_u5_*.py` (live file excluded) |
