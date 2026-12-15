# U1 Foundation - NFR Design Patterns

**Unit**: U1 Foundation | **Depth**: Minimal | **Date**: 2026-12-14
Each pattern names the NFR it serves (`../nfr-requirements/nfr-requirements.md`).

---

## P-1 Single Gateway with a Result Type (NR-1, NR-9, BR-L6)

`LLMClient` is a `typing.Protocol` with `vision_json` and `text_json`, both returning `LLMResponse[M]`. `AnthropicLLMClient` is the only implementation that talks to the network; `FakeLLMClient` (tests) and `SampleLLMClient` (Could slot) implement the same protocol. Services never see SDK exceptions or SDK types.

Constructor (refines `component-methods.md` C-22):

```python
AnthropicLLMClient(
    api_key: str, model: str, effort: Literal["low", "medium", "high"] = "low",
    max_output_tokens: int = 4000, http_client: httpx.Client | None = None,
)
```

`http_client` exists so the client's own tests can pass an `httpx.MockTransport` and exercise the real SDK retry and error paths without network (NR-2, NR-10).

## P-2 Bounded Retry and Timeout, Delegated to the SDK (NR-2, NR-5)

`anthropic.Anthropic(api_key=..., max_retries=1, timeout=anthropic.Timeout(90.0, connect=10.0))`. The SDK retries connection errors, timeouts, 408 / 409 / 429 and 5xx responses with backoff and honours `retry-after`; it does not retry 400 / 401 / 403 / 404. No retry loop is written in project code (matches the SDK guidance and FR-10.1's "retries once").

Validation failures are **not** retried by the client; services apply their own rule (for example FR-2.8: one validation retry per receipt).

## P-3 Exception-to-Kind Mapping (NR-6, TP-5)

Most specific first:

| SDK exception | `status` | `error_kind` |
|---|---|---|
| `anthropic.APITimeoutError` | `unavailable` | `timeout` |
| `anthropic.APIConnectionError` | `unavailable` | `network` |
| `anthropic.RateLimitError` | `unavailable` | `rate_limit` |
| `anthropic.AuthenticationError`, `anthropic.PermissionDeniedError` | `unavailable` | `auth` |
| `anthropic.InternalServerError`, other `APIStatusError` with status >= 500 | `unavailable` | `server` |
| other `anthropic.APIStatusError` (400, 404, 413, ...) | `unavailable` | `api_error` |
| `pydantic.ValidationError` (from parsing) | `invalid_output` | `validation` |

Only the kind is kept; exception messages and response bodies are dropped (they can echo request content).

## P-4 Structured Output: SDK Schema, Project Validation (NR-9)

**[U1-D21, Code Generation]** `client.beta.messages.create(..., output_config={"format": {"type": "json_schema", "schema": anthropic.transform_schema(schema)}, "effort": effort}, betas=["structured-outputs-2025-12-15", "server-side-fallback-2026-07-01"], fallbacks="default")` (Q1 A: server-side refusal fallback, routed by refusal category). The client then checks `stop_reason` first (`refusal` -> `refusal`, `max_tokens` -> `max_tokens`), joins the text blocks, and validates them with `schema.model_validate_json` (failure -> `validation`) (BR-L3).

Why not `beta.messages.parse` (the Gate 1 design): `parse` validates the text inside the SDK call, so a truncated or refused answer raises a validation error before `stop_reason` can be read, and the user would get the wrong message. `transform_schema` is the SDK's public helper that `parse` itself uses, so the schema sent is the same.

If the API rejects an output schema (400), the call returns `unavailable` / `api_error`; each unit's output schema is covered by a test that builds the request with the fake transport.

## P-5 Allow-Listed Structured Logging (NR-7)

`log_event` has only keyword parameters for the allowed fields; values are type- and pattern-checked (BR-E4). There is no generic `**kwargs` path, so new fields need a code change and a review. Handler: `logging.StreamHandler(sys.stderr)`, no file handler. The `anthropic` and `httpx` loggers are set to WARNING, because the SDK logs full request bodies at DEBUG (U1-D23).

## P-6 Atomic Local Persistence (NR-8)

`PreferencesStore.save`: create parent folder; write JSON to `NamedTemporaryFile(dir=parent, delete=False)`; `flush` and `os.fsync`; `os.replace(temp, path)`. `load` catches `OSError`, `UnicodeDecodeError`, `json.JSONDecodeError`, and `pydantic.ValidationError` and returns `corrupt`.

## P-7 Secret Handling (NR-6)

`Settings.api_key: SecretStr | None`; `.get_secret_value()` is called in one place (`build_services`). Error messages are fixed strings (frontend Section 4), never formatted with exception text.

## P-8 Test Isolation (NR-10, NR-13)

`tests/conftest.py`:
- autouse fixture sets `RECEIPTCHEF_PREFERENCES_PATH` to `tmp_path` and removes `ANTHROPIC_API_KEY` unless a test sets it;
- a socket guard (`socket.socket.connect` patched to raise) for every test not marked `live`;
- Hypothesis profiles `ci` (default) and `dev` registered and loaded from `HYPOTHESIS_PROFILE`.
