# Performance Test Instructions

**Stage**: CONSTRUCTION - Build and Test | **Date**: 2026-12-15

## Purpose

ReceiptChef is a single-user app run on the user's own machine (NFR-7.1). NFR-3.1 sets **no response-time target** for the MVP (best effort with a visible progress indicator). Load, stress and throughput tests do not apply: there is no server shared by many users. What is checked instead:

1. **Cost controls (NFR-3.2)**: model calls per request stay within budget.
2. **Observed response times** of real model calls, recorded for information.

## Performance requirements

| Item | Requirement | How it is checked |
|---|---|---|
| Response time | None (NFR-3.1); progress indicator shown | Recorded from the live run. The spinner (`ui/widgets/notices.py`, FR-10.3) is not asserted by any test (AppTest does not keep spinners); check it in the manual click-through |
| Generation calls per recipe request | At most 3 (FR-5.6) | Unit tests (`test_u3_pipeline.py`, `test_u4_followup_service.py` TP-U4-4 call budget); `calls=` in the live report |
| Output tokens per call | At most 4,000 | `test_llm_client.py` (request parameters) |
| Retries | One automatic retry on API failure; one retry on extraction validation failure | `test_llm_client.py`, `test_u2_extraction_service.py` |
| Extraction calls | One per receipt, at most 3 per request | `test_u2_extraction_service.py`, `test_u2_generator_page.py` (four files use the first three) |
| Sample mode | No calls | `test_u1_sample_mode.py` |
| Concurrent users, throughput | Not applicable (local, single user) | - |

## Run

1. Cost-control tests run in the normal suite: `uv run pytest --cov`.
2. Timings: run the live tests with durations:

   ```bash
   uv run pytest -m live -s --durations=0
   ```

   Read `calls=` in each report and the "slowest durations" table at the end. Each duration covers several model calls; divide by the number of calls in that test.

## If something is slow

Response time is driven by the model call. Options, in order: lower `RECEIPTCHEF_EFFORT`, use `claude-haiku-5-5` in development (NFR-1.3), shrink receipt images further in `image_prep`. Do not raise the call budget without a requirements change.
