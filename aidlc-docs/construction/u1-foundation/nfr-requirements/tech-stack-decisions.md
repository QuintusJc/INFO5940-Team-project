# U1 Foundation - Tech Stack Decisions

**Unit**: U1 Foundation | **Date**: 2026-12-14
The stack is fixed by NFR-1 and `technical-environment.md`. U1 records versions and the tool settings.

---

## 1. Runtime Dependencies (`[project.dependencies]`)

| Package | Range | Why this range |
|---|---|---|
| `anthropic` | `>=0.125,<1` | 0.125 (already in `uv.lock`) has `beta.messages.create` with `output_config` (format and effort), `fallbacks`, and the public `transform_schema` helper; staying below 1.0 avoids the 0.x to 1.x SDK changes during the deadline week |
| `pydantic` | `>=2,<3` (prototype range kept) | Pydantic v2 (NFR-1.2) |
| `pillow` | `>=11` (prototype range kept) | Image preparation in U2 (NFR-1.2) |
| `python-dotenv` | `>=1` (prototype range kept) | `.env` loading (NFR-1.2) |
| `streamlit` | `>=1.68,<2` (prototype range kept) | `st.navigation`, `st.html`, `AppTest` |

Only the `anthropic` lower bound changes from the prototype (`>=0.49`). The existing `uv.lock` is updated with `uv lock`, not regenerated from scratch.

## 2. Development Dependencies (`[dependency-groups] dev`)

| Package | Range | Use |
|---|---|---|
| `pytest` | `>=8` | Test runner (NFR-5.1) |
| `pytest-cov` | `>=5` | Coverage (NFR-5.1) |
| `hypothesis` | `>=6.100` | **PBT framework (PBT-09, NFR-6.1)**: Python-native, integrates with pytest, generators (`strategies`) for Pydantic models, built-in shrinking (PBT-08), reproducible failures with `@reproduce_failure` / printed blobs and `derandomize` |
| `ruff` | `>=0.6` | Lint and format (NFR-5.2) |
| `mypy` | `>=1.11` | Type checking (NFR-5.2) |

Installed with `uv add --dev ...` (NFR-1.1: uv only).

## 3. Tool Configuration (`pyproject.toml`)

| Tool | Settings |
|---|---|
| Build | `src/` layout package `receiptchef` (hatchling build backend), so tests import `receiptchef.*` |
| pytest | `testpaths = ["tests"]`; marker `live` (deselected by default with `-m "not live"`); `--strict-markers` |
| coverage | `source = ["src/receiptchef"]`; `omit = ["src/receiptchef/ui/*", "src/receiptchef/app.py"]`; `fail_under = 80` (NFR-5.1) |
| ruff | `line-length = 100`; `target-version = "py312"`; rules `E, F, I, B, UP, S` (S = bandit checks such as `eval`, `pickle`, NFR-1.6) |
| mypy | `strict = true`; `plugins = ["pydantic.mypy"]`; `files = ["src"]` |
| Hypothesis | Profiles in `tests/conftest.py`: `ci` (`derandomize=True`, `print_blob=True`, `deadline=None`) is the default; `dev` (random, `print_blob=True`) via `HYPOTHESIS_PROFILE=dev`. `.hypothesis/` is git-ignored (already) |

## 4. Python Version

`requires-python = ">=3.12"` (NFR-1.1). The dev container runs Python 3.14; code avoids 3.13+ only features.
