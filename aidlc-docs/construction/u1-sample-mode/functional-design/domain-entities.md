# U1 Could Slot (Sample Mode) - Domain Entities

**Stage**: CONSTRUCTION - Functional Design (minimal, R3-Q1 A) | **Unit**: U1 Could slot - sample mode | **Date**: 2026-12-15
**Builds on**: `LLMClient` protocol (U1), `LLMResponse` (U1), `ErrorKind` "sample_mode" and its notice (U1), `ReceiptExtractionSchema` (U2), `GenerationSchema` (U3), real services (U2 to U5)
**Decisions**: S-D1 to S-D8 in `business-rules.md` Section 6

## 1. `SampleResponses` (`infra/sample_llm_client.py`, D-14)

```python
class SampleResponses(FrozenModel):
    format_version: Literal[1]
    description: str
    responses: dict[str, dict[str, Any]]   # raw recorded JSON keyed by schema class name
```

Keys (S-D1): `"ReceiptExtractionSchema"` (the prototype's 13-line Wegmans receipt) and `"GenerationSchema"` (the recorded plan). Infra never imports the service layer: the stored JSON is validated into the `schema` passed at call time (layer rule).

## 2. `SampleLLMClient` (C-28)

| Method | Behavior |
|---|---|
| `vision_json(prompt, image, schema)` / `text_json(prompt, schema)` | Look up `schema.__name__`; validate the recording into `schema` -> `LLMResponse.ok`; no recording -> `LLMResponse.unavailable("sample_mode")`; recording does not validate -> `LLMResponse.invalid("validation")`. Never imports `anthropic`; makes no network call |
| `calls: int` | Count of calls answered (for tests and logs) |

## 3. Recorded Data (`data/sample/journey_a.json`)

- **Receipt** (from prototype `SAMPLE_RECEIPT`, converted to `ReceiptExtractionSchema`): 13 lines (eggs, coffee skyr, strawberry yogurt, skyr, cola, shaved beef, caramelized pecans, white onion, bok choy, green onions, sweet potato, bananas, garlic); the 3 lines the prototype marked uncertain are `unclear` with an explanation, so the review step is shown.
- **Plan** (from prototype `RECEIPT_RECIPE` and `SAMPLE_RECIPE`, converted to `GenerationSchema`): "Beef and bok choy stir-fry" and "Egg fried rice", cuisine chinese, 30 minutes total; confirmed items (beef, bok choy, onion, garlic, green onions, eggs) plus assumed pantry (soy sauce, oil, rice); `allergen_tags` filled (beef: no_beef, vegetarian, vegan; eggs: eggs, vegan; soy sauce: gluten); calories estimated per ingredient; `store_unit_hint` filled for the shopping list.
- **Placeholder image** (S-D3): the bundled bag icon (`assets/bag.webp`) is the image passed to the extraction call; no receipt image is bundled.

## 4. Session State

`SessionStore.sample_mode() -> bool` / `set_sample_mode(on)` (key `rc_sample_mode`, session only, default off).

## 5. Testable Properties (PBT-01)

| ID | Property | Kind | Component | Rule |
|---|---|---|---|---|
| TP-S-1 | Every recording in `journey_a.json` validates into its schema (NFR-5.11), and the recorded plan passes the checks for "no restrictions" and the default preferences | Example (blocking test) | C-28, data | NFR-5.11 |
| TP-S-2 | For any schema name and any prompt, `SampleLLMClient` returns either the validated recording or `unavailable("sample_mode")`; it never raises | Invariant | C-28 | PBT-03 |
| TP-S-3 | For any saved dietary preferences, a sample plan that is shown has no dietary problem (the real checks run, A-10) | Invariant | C-28 + C-09 | PBT-03 |
