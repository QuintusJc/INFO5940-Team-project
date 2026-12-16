# ReceiptChef

ReceiptChef helps international students answer two everyday cooking questions: **What can I cook with the groceries I bought?** and **What do I need to buy for the meals I want?**

- **Generator**: upload up to three grocery receipts, review and confirm the ingredient list (unclear receipt abbreviations are explained), choose the number of dishes, time limit, calorie range, and cuisine, and get checked recipes with total time and approximate calories. If the request cannot be met, the app explains why and offers a clearly labeled Plan B. Dietary restrictions are never relaxed.
- **Planner**: describe what you want to eat and get dishes plus a combined shopping list; items already on your confirmed ingredient list are marked "already have".
- **Follow-up**: buttons and a chat box to replace an ingredient, change the number of dishes, explain a step, and more.

## Status

The app is being built through the AI-DLC workflow (Construction, December 14-16, 2026). The design is in [`aidlc-docs/`](aidlc-docs/), with requirements in [`aidlc-docs/inception/requirements/requirements.md`](aidlc-docs/inception/requirements/requirements.md).

**Scope change (2026-12-14):** ingredient-photo recognition (fridge, pantry, or counter photos) was cut from the MVP because it could not be finished by the team's December 11 cut point. Generator starts from receipts; items bought without a receipt can be added by hand.

**Early prototype:** a prototype built before Construction (a dish-photo mode and a single-receipt flow) is kept for reference on the branch `prototype/reference-snapshot`. Its image preparation, review-table layout, grocery-list layout, and ingredient icons were adapted into the new app, which replaced the prototype; everything else was rebuilt through the AI-DLC workflow. Its dish-photo mode and dish-image prompt were dropped and are not part of the app.

## Run the app

From the repository root, use **uv** with **Python 3.12 or later**:

```sh
uv run streamlit run src/receiptchef/app.py
```

Create a local `.env` file in the repository root (copy `.env.example`) with your Anthropic API key. The model defaults to `claude-sonnet-5-5` and can be changed with `RECEIPTCHEF_MODEL`:

```dotenv
ANTHROPIC_API_KEY=your_api_key_here
RECEIPTCHEF_MODEL=claude-sonnet-5-5
```

Without a key, the app shows a setup message. Receipt images stay in session memory only, EXIF metadata is removed before an image is sent, and Git ignores `.env`.

Your dietary preferences are saved in `.receiptchef/preferences.json` in the repository root (ignored by Git). Use **Settings > Clear preferences** to delete them.

### Checks for developers

```sh
uv sync                      # install the app and the dev tools
uv run pytest --cov          # tests (no real API calls) with the 80% coverage check
uv run ruff check src tests  # lint
uv run ruff format src tests # format
uv run mypy src              # type check
```

Property-based tests use Hypothesis with a fixed-seed profile by default; set `HYPOTHESIS_PROFILE=dev` for random examples.

Full build and test instructions will be added at the end of Construction.

## Project notes

ReceiptChef is an **INFO 5940 team project** built with Python, Streamlit, Pillow, Pydantic, and the Anthropic SDK.

| Resource | What you'll find |
| --- | --- |
| [Product vision](vision.md) | The student cooking problem, intended features, and project scope |
| [Technical environment](technical-environment.md) | Architecture, model integration, and testing plans |
| [Requirements](aidlc-docs/inception/requirements/requirements.md) | Product requirements (Revision 3) |
| [AI-DLC audit](aidlc-docs/audit.md) | Team decisions and approvals from the design process |

## Team

| Contributor | NetID | Project responsibility |
| --- | --- | --- |
| ShuYi Wang | sw2536 | AI-DLC workflow and process records |
| Zhiqu Ran | zr226 | Technical environment document |
| Jiahui Chen | jc3954 | README and product vision |
| Hefeng Zhang | hz822 | README and product vision |
| Yueming Wu | yrw2 | AI-DLC workflow and process records |

## Credits

- Ingredient pixel art (`src/receiptchef/assets/ingredients/`): Hefeng Zhang.
- Wordmark font: licensed under the SIL Open Font License (`src/receiptchef/assets/OFL.txt`).
