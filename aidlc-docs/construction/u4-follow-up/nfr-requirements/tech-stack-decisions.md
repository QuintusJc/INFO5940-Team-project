# U4 Follow-Up - Tech Stack Decisions

**Stage**: CONSTRUCTION - NFR Requirements (minimal) | **Unit**: U4 Follow-Up | **Date**: 2026-12-15

- **No new dependencies.** Pydantic schemas, the U1 `LLMClient.text_json`, the U3 `RecipePipeline`, Streamlit widgets (`st.button`, `st.selectbox`, `st.multiselect`, `st.radio`, `st.text_area` with `max_chars`, `st.chat_message`), Hypothesis.
- **Model and effort** unchanged (`RECEIPTCHEF_MODEL`, `RECEIPTCHEF_EFFORT`).
- **Tests**: `tests/test_u4_*.py` (flat, like U3-D15); data from `tests/u3_data.py`.
