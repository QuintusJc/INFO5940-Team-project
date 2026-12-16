# U1 Foundation - Logical Components

**Unit**: U1 Foundation | **Date**: 2026-12-14

---

## 1. Files Created or Replaced by U1

| Layer | File | Component | Patterns |
|---|---|---|---|
| Domain | `src/receiptchef/domain/models.py` | C-13 (initial set + `PromptParts`, `PromptMessage`, `PreparedImage`, `ErrorKind`) | - |
| Domain | `src/receiptchef/domain/results.py` | C-14 | P-1 |
| Infra | `src/receiptchef/infra/config.py` | C-21 `Settings`, `load_settings` | P-7 |
| Infra | `src/receiptchef/infra/llm_client.py` | C-22 `LLMClient`, `AnthropicLLMClient` | P-1 to P-4 |
| Infra | `src/receiptchef/infra/preferences_store.py` | C-24 | P-6 |
| Infra | `src/receiptchef/infra/data_loader.py` | C-25 generic `load_json_model(path, model)` (typed loaders added by U3) | - |
| Infra | `src/receiptchef/infra/logging_setup.py` | C-26 `configure_logging`, `log_event` | P-5 |
| Services | `src/receiptchef/services/registry.py` | `Services` dataclass (U1-D13) | - |
| UI | `src/receiptchef/app.py` | C-01 (replaces prototype) | - |
| UI | `src/receiptchef/ui/session.py` | C-07 | - |
| UI | `src/receiptchef/ui/pages/onboarding.py`, `settings.py`, `generator.py` (placeholder), `planner.py` (placeholder) | C-02, C-05, C-03 / C-04 stubs | - |
| UI | `src/receiptchef/ui/widgets/notices.py`, `dietary_form.py`, `banner.py` | C-06 | P-7 |
| Tests | `tests/conftest.py`, `tests/strategies.py`, `tests/fakes/fake_llm_client.py` | T-01, T-02 | P-8 |
| Project | `pyproject.toml`, `uv.lock`, `.env.example`, `.gitignore` | Project setup | - |

Empty `__init__.py` files are created for `domain`, `infra`, `services`, `ui`, `ui/pages`, `ui/widgets`, and `tests/fakes`.

`banner.py` holds the prototype `kitchen_banner()` adapted (reads `assets/wordmark.woff2`, `kitchen-art.webp`, `kitchen.css`; new tagline). It is part of C-06 (**U1-D16**: a separate widget file instead of code inside `app.py`, so pages and the setup message share it).

## 2. Dependencies Between U1 Components

```mermaid
flowchart LR
    App["app.py"] --> Pages["ui pages"]
    App --> Session["ui/session.py"]
    App --> Registry["services/registry.py"]
    App --> Config["infra/config.py"]
    App --> Prefs["infra/preferences_store.py"]
    App --> Log["infra/logging_setup.py"]
    Pages --> Widgets["ui widgets"]
    Pages --> Session
    Pages --> Prefs
    Registry --> LLM["infra/llm_client.py"]
    LLM --> Domain["domain models and results"]
    LLM --> Log
    Prefs --> Domain
    Session --> Domain
    Widgets --> Domain
```

Text alternative: `app.py` uses the pages, session store, service registry, config, preferences store and logging. Pages use widgets, the session store and the preferences store. The service registry holds the LLM client. The LLM client, preferences store, session store and widgets depend on the domain models; the LLM client also logs. Nothing in `domain/` depends on another layer.

## 3. Prototype Handling (D-15, `unit-of-work.md` U1)

| Action | Detail |
|---|---|
| Restore assets | `git checkout e797206 -- src/receiptchef/assets/` (13 new `.webp` icons, `ingredient-catalog.json`, banner files) |
| Delete | the 13 `.png` icons from `1c84544`; `src/receiptchef/prompts/dish-pixel-art.md`; `assets/interface-preview.png`, `assets/grocery-list-preview.png`, `assets/labeled-preview.png` (dish-photo screenshots) |
| Replace | `src/receiptchef/app.py` with the C-01 app shell |
| Keep until U3 | `src/receiptchef/kitchen.py`, `tests/test_prototype.py` (U2 and U3 adapt their parts). **U1-D17**: `tests/test_prototype.py` imports `kitchen` as a top-level module; once the package layout exists it is marked `pytest.mark.skip(reason="prototype reference, removed in U3")` if it no longer imports, so the test suite stays green. **[S4]** Both files were deleted at the end of U3 (U3-D16, commit `4e51005`). |
