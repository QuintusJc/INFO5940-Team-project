# U1 Foundation - Business Rules

**Unit**: U1 Foundation | **Date**: 2026-12-14 | **Stories**: US-ONB-01, US-ONB-02 (U1 part), US-ONB-03, US-TRU-01, US-ERR-01 (U1 part)

---

## 1. Preferences (FR-1, C-13, C-24)

| ID | Rule | Source |
|---|---|---|
| BR-P1 | The checklist offers exactly the 11 `DietaryOption` values; "Other restrictions" is optional free text | FR-1.2 |
| BR-P2 | "Save" with no box checked and no other text is stored as `onboarding_state="none"`; "I have none" stores `none` and clears any checked boxes and text; "Skip" stores `skipped` with nothing selected | FR-1.3, US-ONB-01 Scenario 3, A-5 |
| BR-P3 | `none` and `skipped` never carry options or text (model validator) | FR-1.3 |
| BR-P4 | `other_text` is stripped; empty becomes `None`; more than 200 characters is rejected by the model, and the form stops input at 200 with a counter | FR-1.2, NFR-2.4, US-ONB-01 Scenario 4 |
| BR-P5 | Preferences are written to one JSON file (`PreferencesFile`, `schema_version` 1, options sorted) in `.receiptchef/`, which is git-ignored. The folder is created when needed. Writing uses a temporary file in the same folder and `os.replace`, so a crash never leaves half a file | FR-1.4, NFR-1.7, NFR-2.7 |
| BR-P6 | `load` returns `missing` (no file), `ok`, or `corrupt` (cannot be read, not JSON, fails validation, other version). It never raises | US-ONB-02 Scenario 4 |
| BR-P7 | `corrupt`: the app shows "Your saved dietary preferences could not be loaded. Please enter them again." and shows onboarding. The corrupt file is replaced when the user saves | US-ONB-02 Scenario 4 |
| BR-P8 | "Clear preferences" needs a second click on "Yes, delete my preferences". Clearing deletes the file (no error if already gone), empties the session copy, and the app returns to onboarding | FR-1.6, US-ONB-03 Scenario 2 |
| BR-P9 | Saving in Settings while a plan is shown sets `preferences_changed` and shows "Your current plan was made with your previous preferences." U3 adds the regenerate offer | US-ONB-03 Scenario 3 |
| BR-P10 | The session copy (`SessionStore.dietary`) is the value every later request reads; it is set from the file at startup and after every save (FR-1.7 is enforced by U3 to U5) | FR-1.7, US-ONB-02 Scenario 2 |

## 2. Startup and Routing (C-01)

| ID | Rule | Source |
|---|---|---|
| BR-S1 | Missing API key (BR-C1): the app shows the setup message and stops; no model client is created and no model call is attempted. Onboarding and Settings are still not shown, so the message is the only screen (sample-mode offer is added by the Could slot) | FR-10.4, US-TRU-01 Scenario 1 |
| BR-S2 | Preferences `missing` or `corrupt`: navigation contains only the Onboarding page | FR-1.1, US-ONB-02 Scenario 4 |
| BR-S3 | Preferences `ok`: navigation contains Generator, Planner, and Settings; Generator is the default page | US-ONB-02 Scenario 1 |
| BR-S4 | U1 registers Generator and Planner as placeholder pages ("Coming soon"); U2 and U5 replace their bodies (**U1-D11**) | `unit-of-work.md` file ownership |
| BR-S5 | The banner (wordmark, kitchen art, tagline "Turn your grocery receipts into recipes that fit your diet.") is shown at the top of every page; the art is decorative (`alt=""`) | D-15 |

## 3. Configuration (C-21)

| ID | Rule | Source |
|---|---|---|
| BR-C1 | The API key is read from `ANTHROPIC_API_KEY` (environment first, then the project `.env`); empty or `your_api_key_here` counts as missing | FR-10.4, NFR-2.1 |
| BR-C2 | The key is never shown on screen, never logged, and never included in an error or `LLMResponse` | US-TRU-01 Scenario 2, NFR-2.6 |
| BR-C3 | `.env` and `.receiptchef/` are in `.gitignore`; `.env.example` is committed with `ANTHROPIC_API_KEY=` and `RECEIPTCHEF_MODEL=claude-sonnet-5-5` | US-TRU-01 Scenario 3, NFR-2.1, NFR-2.7 |

## 4. Model Calls (C-22)

| ID | Rule | Source |
|---|---|---|
| BR-L1 | Every model call goes through `LLMClient` (`vision_json` / `text_json`); only `infra/llm_client.py` imports `anthropic` | NFR-1.4, D-6 |
| BR-L2 | Network error, timeout, rate limit, or server error: retried once automatically (SDK `max_retries=1`); if the retry fails the client returns `unavailable` with an `error_kind` | FR-10.1, NFR-3.2, US-ERR-01 Scenario 2 |
| BR-L3 | Output is limited to 4,000 tokens. The response is validated against the requested Pydantic schema; a validation failure, a `max_tokens` stop, or a refusal returns `invalid_output` (services decide whether to retry, for example FR-2.8) | NFR-3.2, NFR-2.5 |
| BR-L4 | `ok` has a value and no `error_kind`; `unavailable` and `invalid_output` have an `error_kind` and no value | C-14 |
| BR-L5 | An authentication error (bad key) returns `unavailable` with `error_kind="auth"`; it is not retried | FR-10.1 |
| BR-L6 | The client never raises to its caller for API or validation failures; programming errors (wrong argument types) still raise | Q11 B |

## 5. Errors, Progress, and Logging (C-06, C-26)

| ID | Rule | Source |
|---|---|---|
| BR-E1 | Every model call in the UI runs inside `notices.progress(label)` (a spinner with a plain-language label) (**U1-D12**) | FR-10.3, US-ERR-01 Scenario 1 |
| BR-E2 | When a call returns `unavailable`, the page shows `notices.model_error(error_kind)`: a plain-language message and a "Try again" button; no stack trace (**U1-D12**). `auth` says to check the key in `.env` | FR-10.1, US-ERR-01 Scenario 3 |
| BR-E3 | Errors never clear session state; "Try again" re-runs only the failed step | FR-10.2, US-ERR-01 Scenario 4 |
| BR-E4 | `log_event` accepts only its named fields; `stage` and `step` must match `[a-z_]{1,40}`; counts are non-negative integers; `error_kind` must be an `ErrorKind`. Anything else raises `ValueError` in tests and is dropped (with a `log_rejected` event) at run time | NFR-2.6 |
| BR-E5 | Logs go to standard error only, as one `key=value` line per event; no log files (NFR-1.7) | NFR-2.6, NFR-1.7 |
| BR-E7 | Third-party loggers that can print request content (`anthropic`, `httpx`) are capped at WARNING (U1-D23) | NFR-2.6 |
| BR-E6 | The allergen notice and the calorie notice texts are defined once in `notices.py` | FR-1.9, NFR-4.3, NFR-4.4 |

## 6. Design Decisions Taken in U1 Functional Design

Each decision is reflected in `component-methods.md` (Revision 3, U1 note) where it changes a method list.

| ID | Decision | Why |
|---|---|---|
| U1-D1 | Models are frozen and forbid extra fields | Prevents accidental in-place edits and silent extra fields from model output |
| U1-D2 | Preferences file has a `schema_version` wrapper | A later format change can be detected as `corrupt` instead of crashing |
| U1-D3 | `PromptParts`, `PromptMessage`, `PreparedImage` are defined in `domain/models.py` | Named in Application Design without a home; infrastructure may only import `domain` |
| U1-D4 | `error_kind` is a fixed Literal set | Guarantees no free text (prompts, receipt lines, key) reaches results or logs |
| U1-D5 | Model-filled fields default to `None` / `[]` | Same models can serve as output schemas; U3 decides |
| U1-D6 | The `your_api_key_here` placeholder counts as missing | Adopted from the prototype; common copy-paste mistake |
| U1-D7 | `RECEIPTCHEF_PREFERENCES_PATH` overrides the preferences location | Tests never touch the real file |
| U1-D8 | Model effort is a setting, default `low` | Keeps calls inside the 4,000-token cap and fast; see `nfr-requirements.md` NR-4 |
| U1-D9 | `api_key` is a `SecretStr` | Printing or logging settings cannot reveal the key |
| U1-D10 | SessionStore gains `preferences_changed` | Needed for US-ONB-03 Scenario 3 across U1 and U3 |
| U1-D11 | U1 registers placeholder Generator and Planner pages | The app shell and navigation can be tested before U2 and U5 |
| U1-D12 | `notices.progress(label)` and `notices.model_error(error_kind) -> bool` are added to the notices widget | One consistent progress and error pattern for every unit (FR-10.1, FR-10.3) |
| U1-D13 | `Services` (a dataclass holding `llm_client` and, later, each unit's services) lives in `services/registry.py`; `build_services` stays in `app.py` | Pages need the `Services` type; importing it from `app.py` would create an import cycle |
| U1-D14 | One `dietary_form` widget shared by Onboarding and Settings (`ui/widgets/dietary_form.py`) | Same rules and labels in both places |
| U1-D15 | UI smoke tests use Streamlit `AppTest` with fixed widget keys | Lets integration checkpoint 1 run as a test; UI stays outside the coverage target |
| U1-D16 | Banner code lives in `ui/widgets/banner.py` (adapted prototype `kitchen_banner`) | Shared by every page and the setup message |
| U1-D17 | `tests/test_prototype.py` is skipped (not deleted) if it stops importing after the layout change; U3 deletes it | Keeps the suite green without removing a U3-owned clean-up step |
| U1-D18 | (Code Generation) `kitchen.py` and `tests/test_prototype.py` are excluded from coverage, ruff and mypy until U3 deletes them | Prototype reference code is not part of the approved design; it must not lower the coverage target or fail lint (NFR-5.1, NFR-5.2) |
| U1-D19 | (Code Generation) `PipelineResult` gains `error_kind: ErrorKind | None` and list / count fields default to empty / 0 | When the pipeline returns `unavailable`, the page needs the kind to pick the error message (`notices.model_error`, BR-E2) |
| U1-D20 | (Code Generation) The `.env` location can be overridden with `RECEIPTCHEF_DOTENV_PATH` (default: project root `.env`); environment variables already set win over `.env` | Tests must never read a developer's real key (NR-10); matches the prototype's project-root `.env` |
| U1-D21 | (Code Generation) The client calls `beta.messages.create` with the schema from `anthropic.transform_schema` and validates the text itself, instead of `beta.messages.parse` | `parse` validates inside the SDK call, so `max_tokens` and `refusal` could not be told apart from a validation error (BR-L3) |
| U1-D22 | (Code Generation) The LLM client logs `stage=llm`; services log their own stage events | Keeps the `LLMClient` protocol signature as designed (shared contract) |
| U1-D23 | (Code Generation) `configure_logging` holds the `anthropic` and `httpx` library loggers at WARNING, whatever `RECEIPTCHEF_LOG_LEVEL` or `ANTHROPIC_LOG` say | A U1 test showed the SDK logs full request bodies (prompt and receipt text) at DEBUG, which NFR-2.6 forbids |

**Requirements and stories impact check (standing rule)**: none of U1-D1 to U1-D23 changes a requirement or story. Q1 (answered A) added a note to NFR-1.3 about the server-side refusal fallback.
