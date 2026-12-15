# U5 Planner - Tech Stack Decisions

**Stage**: CONSTRUCTION - NFR Requirements (minimal) | **Unit**: U5 Planner | **Date**: 2026-12-15

- **No new dependencies.** Standard library `fractions.Fraction` for exact amounts; Streamlit `st.switch_page`, `st.columns`, `st.checkbox`; Hypothesis.
- **Tests**: `tests/test_u5_*.py` (flat); data from `tests/u3_data.py` and `tests/u4_data.py`.
