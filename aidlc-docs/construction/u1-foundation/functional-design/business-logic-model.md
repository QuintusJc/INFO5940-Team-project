# U1 Foundation - Business Logic Model

**Unit**: U1 Foundation | **Date**: 2026-12-14
Rules referenced as BR-xx are in `business-rules.md`; entities in `domain-entities.md`.

---

## 1. App Start (C-01 `main`)

```mermaid
flowchart TD
    A["Streamlit run"] --> B["configure_logging and load_settings"]
    B --> C{"API key present?"}
    C -- "No" --> D["Banner and setup message, then stop"]
    C -- "Yes" --> E["PreferencesStore.load"]
    E --> F{"Load status"}
    F -- "missing" --> G["Navigation: Onboarding only"]
    F -- "corrupt" --> H["Could-not-load message"]
    H --> G
    F -- "ok" --> I["SessionStore.set_dietary"]
    I --> J["Navigation: Generator, Planner, Settings"]
    G --> K["Run selected page"]
    J --> K
```

Text alternative: on every run the app configures logging and loads settings. Without an API key it shows the banner and the setup message and stops (BR-S1). Otherwise it loads preferences. Missing or corrupt preferences give a navigation with only Onboarding (corrupt also shows the could-not-load message, BR-P7). Valid preferences are copied into the session and the navigation shows Generator (default), Planner and Settings (BR-S3). The selected page then runs.

`build_services(settings)` is cached with `st.cache_resource`, so the Anthropic client is created once per server process and model (**U1-D13**). The preferences file is read on each run (it is small); the session copy is refreshed from it.

## 2. Onboarding (C-02, US-ONB-01)

1. Show a short explanation of Generator (receipts to recipes) and Planner (meal ideas to a shopping list), and the allergen notice (FR-1.9).
2. Show the dietary form: 11 checkboxes (BR-P1) and "Other restrictions" (max 200 characters with counter, BR-P4).
3. Buttons:
   - **Save** -> build `DietaryPreferences` (`saved`, or `none` if nothing was entered, BR-P2) -> `PreferencesStore.save` -> `SessionStore.set_dietary` -> rerun (navigation now shows the main pages).
   - **I have none** -> `none` with nothing selected -> save -> rerun.
   - **Skip** -> `skipped` -> save -> rerun.
4. A save failure (for example, a read-only folder) shows "Your preferences could not be saved on this computer." The app continues with the preferences in the session only for this run.

## 3. Settings (C-05, US-ONB-03)

1. Show the current preferences in the same form, pre-filled from the session copy.
2. **Save changes** -> save as in onboarding -> update session copy -> if `SessionStore.current_result()` is not `None`, set `preferences_changed` and show the old-preferences note (BR-P9).
3. **Clear preferences** -> confirmation button -> `PreferencesStore.clear` -> `SessionStore.set_dietary(None)` -> rerun -> navigation shows Onboarding (BR-P8).

## 4. Model Call (C-22 `AnthropicLLMClient`)

1. Build the request: `system` from `PromptParts.system`; messages from `PromptParts.messages`. For `vision_json`, the image block (base64, `PreparedImage.media_type`) is placed before the text of the last user message.
2. Call `client.beta.messages.create(model, max_tokens=4000, system, messages, output_config={format: JSON schema from anthropic.transform_schema(schema), effort: settings.effort})` (U1-D21, `nfr-design-patterns.md` P-4) with the client set to `max_retries=1` and a timeout (`nfr-design.md` P-2). Server-side refusal fallback is on (`betas=["server-side-fallback-2026-07-01"]`, `fallbacks="default"`; Q1 A, NFR-1.3 note).
3. Classify the outcome:
   - SDK exception -> `unavailable` with the mapped `error_kind` (P-3); logged with its `error_kind` (step 4).
   - `stop_reason == "refusal"` -> `invalid_output`, `refusal`.
   - `stop_reason == "max_tokens"` -> `invalid_output`, `max_tokens`.
   - Pydantic validation error of the joined text blocks, or no text -> `invalid_output`, `validation`.
   - Otherwise -> `ok` with the parsed value.
4. Log one event: stage `llm`, step `vision_json` / `text_json`, duration in ms, `error_kind` if any (**U1-D22**, Code Generation: the client does not take a stage argument, so the `LLMClient` protocol stays as designed; services log their own stage events such as `stage=extraction`). Never the prompt, the image, the output, or the key.

## 5. Error and Progress Pattern for Pages (C-06 notices, used by U2 to U5)

```text
with notices.progress("Reading receipt 1 of 2..."):
    response = services.llm_client...   (or a service that calls it)
if response is unavailable:
    if notices.model_error(response.error_kind):   # True when "Try again" was clicked
        re-run the same step (session state untouched)
```

`model_error` shows the message from the `error_kind` table in `frontend-components.md` Section 4 and returns whether the "Try again" button was clicked in this run (BR-E2, BR-E3).

## 6. Logging (C-26)

`configure_logging()` sets the `receiptchef` logger to `INFO` (or `RECEIPTCHEF_LOG_LEVEL`) with a standard-error handler, once per process. `log_event(...)` checks the fields (BR-E4) and writes `event stage=... step=... duration_ms=... [revisions=...] [error_kind=...] [item_count=...] [unclear_count=...]`.
