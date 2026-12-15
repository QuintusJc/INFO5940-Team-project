# U3 Recipe Engine - Tech Stack Decisions

**Stage**: CONSTRUCTION - NFR Requirements (minimal) | **Unit**: U3 Recipe Engine | **Date**: 2026-12-15

- **No new dependencies.** Pydantic for schemas and data files, the U1 `LLMClient` for `text_json`, Streamlit widgets (`st.form`, `st.radio`, `st.container`, `st.markdown`), Hypothesis for properties, the standard library `base64` and `functools.cache` for icons.
- **Model and effort**: unchanged (`RECEIPTCHEF_MODEL`, default `claude-sonnet-5-5`; `RECEIPTCHEF_EFFORT`, default `low`). The live run reports whether low effort gives plans that pass the checks; changing the default would be a separate decision.
- **Data files**: `data/reference_recipes.json`, `data/dietary_terms.json` (project root `data/`, NFR-1.5), loaded once per process by `build_services` (cached with the services).
- **Tests**: `tests/test_u3_*.py` (flat, U3-D15); hand-made term and reference fixtures in `tests/u3_data.py`.
