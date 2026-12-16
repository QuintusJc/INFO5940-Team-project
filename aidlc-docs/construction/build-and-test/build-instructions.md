# Build Instructions

**Stage**: CONSTRUCTION - Build and Test | **Date**: 2026-12-15 | **Units**: U1 Foundation (with Could slot sample mode), U2 Receipt Intake, U3 Recipe Engine, U4 Follow-Up, U5 Planner

ReceiptChef is one Python package (`src/receiptchef/`) run locally with Streamlit (NFR-7.1). "Build" here means: install the locked dependencies, pass the static checks, build the wheel, and start the app.

## Prerequisites

- **Build tool**: uv (run on 0.13.13). No pip, poetry or conda (NFR-1.6).
- **Python**: 3.12 or newer (`requires-python = ">=3.12"`; team environment 3.14.2 managed by uv). On a fresh machine uv may pick any supported version (a clean clone picked 3.13). **The suite must pass on 3.12, 3.13 and 3.14** (change request 2026-12-16); see step 6.
- **Dependencies** (from `pyproject.toml`, locked in `uv.lock`): anthropic, pillow, pydantic, python-dotenv, streamlit. Dev group: hypothesis, mypy, pytest, pytest-cov, ruff.
- **Environment variables** (in `.env`, git-ignored; see `.env.example`):
  - `ANTHROPIC_API_KEY`: needed for real use and for the live tests only. Without it the app starts and shows the setup message (and offers sample mode).
  - `RECEIPTCHEF_MODEL` (optional, default `claude-sonnet-5-5`), `RECEIPTCHEF_EFFORT` (optional, default `low`), `RECEIPTCHEF_LOG_LEVEL` (optional).
- **System**: Linux, macOS or Windows; about 500 MB disk for the virtual environment; network access only for the Anthropic API (NFR-7.2).

## Build Steps

### 1. Install dependencies

```bash
uv sync --frozen
```

`--frozen` installs exactly what `uv.lock` records and fails if the lock is out of date.

### 2. Configure the environment

```bash
cp .env.example .env      # first time only
# then put your key in .env:  ANTHROPIC_API_KEY=sk-ant-...
```

Never commit `.env` (NFR-2.1). Check with `git check-ignore .env` (prints `.env`).

### 3. Static checks (lint, format, types)

```bash
uv run ruff check src tests
uv run ruff format --check src tests
uv run mypy
```

`mypy` runs in strict mode on `src/` (configured in `pyproject.toml`).

### 4. Build the package

```bash
uv build
```

### 5. Start the app

```bash
uv run streamlit run src/receiptchef/app.py
```

Open `http://localhost:8501`. For a headless check (no browser):

```bash
uv run streamlit run src/receiptchef/app.py --server.headless true --server.port 8599 &
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8599/_stcore/health   # expect 200
kill %1
```

### 6. Run the checks on each supported Python version

uv downloads the requested Python if needed. Use a separate environment per version, outside the repository, so the project's `.venv` is not replaced and nothing new appears in `git status`:

```bash
for v in 3.12 3.13 3.14; do
  UV_PROJECT_ENVIRONMENT=/tmp/receiptchef-venv-$v uv run --python $v pytest -q --cov
done
```

Delete the environments afterwards with `rm -rf /tmp/receiptchef-venv-*`. Expected: the same pass count on every version.

## Verify Build Success

- **Expected output**:
  - `uv sync --frozen`: "Checked 61 packages" (or an install list on first run)
  - `ruff check`: "All checks passed!"
  - `ruff format --check`: "96 files already formatted"
  - `mypy`: "Success: no issues found in 50 source files"
  - `uv build`: builds `dist/receiptchef-0.1.0.tar.gz` and `dist/receiptchef-0.1.0-py3-none-any.whl`
  - Health check: `200`
- **Build artifacts**: `dist/` (git-ignored); `.venv/` (git-ignored). The app needs no build artifact to run.
- **Acceptable warnings**: none seen.

## Troubleshooting

### Dependency errors

- **Cause**: `uv.lock` out of date with `pyproject.toml`, or no network.
- **Solution**: run `uv lock` (only if `pyproject.toml` changed on purpose), then `uv sync --frozen` again. Commit the updated `uv.lock`.

### Type or lint errors

- **Cause**: new code without type hints, or unformatted code.
- **Solution**: `uv run ruff format src tests`, then `uv run ruff check --fix src tests`, then fix what `mypy` reports by hand.

### Tests fail on Python 3.12 or 3.13 with `NameError` (pass on 3.14)

- **Cause**: a page function passed to `AppTest.from_function` uses a non-built-in name (for example `Any`) in a parameter annotation or default. AppTest runs only the function's source, and before 3.14 annotations are evaluated.
- **Solution**: use built-in names only in that signature (for example `fake: object`) and import inside the function body. The guard test in `tests/test_architecture.py` reports the function by name.

### App shows the setup message

- **Cause**: `ANTHROPIC_API_KEY` is missing or still the placeholder in `.env`.
- **Solution**: set the key and restart, or choose sample mode on the setup screen (US-TRU-04).
