# U1 Foundation - NFR Requirements Plan

**Stage**: CONSTRUCTION - NFR Requirements (minimal) | **Unit**: U1 Foundation | **Date**: 2026-12-14

## Steps

- [x] Map requirements NFR-1 to NFR-7 to U1 checks -> `nfr-requirements.md` (NR-1 to NR-14)
- [x] Record versions and tool settings; record Hypothesis as the PBT framework (PBT-09) -> `tech-stack-decisions.md`
- [x] Check the installed SDK (`anthropic` 0.125.0) for the features the client needs: `beta.messages.parse` with `output_format`, `output_config` (effort), `fallbacks`; typed errors `APITimeoutError`, `APIConnectionError`, `RateLimitError`, `AuthenticationError`, `InternalServerError`, `APIStatusError`
- [x] Check impact on requirements and stories: Q1 answered A -> note added to NFR-1.3 (user confirmed); no story change

## Questions

Please answer by filling in the letter after `[Answer]:`. If left blank at the Gate 1 approval, the recommended option stands.

### Question 1 - Refusal fallback for `claude-sonnet-5-5`
Sonnet 5.5 can stop with a safety refusal (`stop_reason: "refusal"`), which for receipts and recipes should be rare. The API offers a server-side fallback: if Sonnet 5.5 refuses, the same request is re-run inside the same call on a model the API picks (`fallbacks: "default"`, beta header `server-side-fallback-2026-07-01`). Anthropic's guidance is to turn it on by default for this model. A refused-then-rescued answer comes from a different model than `RECEIPTCHEF_MODEL`, so requirement NFR-1.3 would get a one-line note.

A) Turn the fallback on; add the note to NFR-1.3 ("a refused request may be completed by the API's fallback model"); a refusal that still comes back is `invalid_output` / `refusal` (recommended)
B) No fallback; every refusal is `invalid_output` / `refusal` and the user sees "Try again"; NFR-1.3 unchanged
X) Other (please describe after [Answer]: tag below)

[Answer]: A (Shuyi, 2026-12-14)
