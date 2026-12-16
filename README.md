# ReceiptChef

ReceiptChef helps international students answer two everyday cooking questions: **What can I cook with the groceries I bought?** and **What do I need to buy for the meals I want?**

- **Generator**: upload up to three grocery receipts, review and confirm the ingredient list (unclear receipt abbreviations are explained), choose the number of dishes, time limit, calorie range, and cuisine, and get checked recipes with total time and approximate calories. If the request cannot be met, the app explains why and offers a clearly labeled Plan B. Dietary restrictions are never relaxed.
- **Planner**: describe what you want to eat and get dishes plus a combined shopping list; items already on your confirmed ingredient list are marked "already have".
- **Follow-up**: buttons and a chat box to replace an ingredient, change the number of dishes, explain a step, and more.

ReceiptChef is an **INFO 5940 team project**. It is a local Streamlit app built with Python, Pillow, Pydantic, and the Anthropic SDK.

## Team

| Contributor | NetID | Project responsibility |
| --- | --- | --- |
| ShuYi Wang | sw2536 | AI-DLC workflow and process records |
| Zhiqu Ran | zr226 | Technical environment document |
| Jiahui Chen | jc3954 | README and product vision |
| Hefeng Zhang | hz822 | README and product vision |
| Yueming Wu | yrw2 | AI-DLC workflow and process records |

## How we built it

- **Coding agent:** Claude Code, driven by the AI-DLC rule files loaded through [`CLAUDE.md`](CLAUDE.md) (rule details in `.aidlc-rule-details/`).
- **Development methodology:** AI-DLC **v1.0.1** (Inception, then Construction with Build and Test; Operations is a placeholder and was not run).
- **Product API:** Anthropic Claude API, default model Claude Sonnet 5.5 (`claude-sonnet-5-5`).
- **Deployment:** local web app; no cloud hosting.

The full process record is in [`aidlc-docs/`](aidlc-docs/): every prompt, answer, and approval is in [`audit.md`](aidlc-docs/audit.md), and stage progress is in [`aidlc-state.md`](aidlc-docs/aidlc-state.md).

## Project overview

### 1. The problem, and why an LLM fits

International students shop at local supermarkets where some familiar ingredients are hard to find and many products are unfamiliar. Receipts are full of store abbreviations (for example `GRN ONION BCH`), and online recipes often need ingredients the student does not have or more time than they want to spend. ReceiptChef turns the groceries a student already bought into practical meals that fit a time limit, a calorie range, a cuisine (Chinese, Italian, or Mexican), and their dietary restrictions, and turns meal ideas into a shopping list.

An LLM fits this problem because the hard parts are reading and language tasks: reading a photographed receipt, expanding abbreviations into plain ingredient names, explaining unfamiliar products, writing recipes from a free-form ingredient list, and answering open follow-up questions. Fixed rules or OCR alone cannot do these. The parts that must be exact (calorie totals, time limits, dietary safety) are done in Python, not left to the model.

### 2. How the LLM is integrated in the product

All model calls go through one module, `src/receiptchef/infra/llm_client.py`, the only file that imports `anthropic`. Every model output is returned as structured JSON and validated with **Pydantic** before the app uses it. The app, not the model, decides which steps run. ([Technical environment](technical-environment.md) has the full design.)

1. **Receipt extraction (Claude vision).** One vision call per receipt image (1 to 3 images). Before an image is sent, it is resized and its EXIF metadata (including GPS location) is removed. The model returns purchased item lines only, each with the raw receipt text, an ingredient name, the quantity "on receipt", a status (food, unclear, non-food), and a plain-language explanation for unclear items. The output is validated with Pydantic, retried once if invalid, and payment or loyalty numbers are masked by a Python guard.
2. **User confirmation (no model call).** The user reviews the combined list: renames items, removes items, adds ingredients and pantry staples by hand, and resolves every item marked "Needs review". Only the confirmed list goes to recipe generation.
3. **Fixed recipe pipeline.** In a fixed order: the app finds matching reference dishes in `data/reference_recipes.json` (90 dishes, team-reviewed) and adds them to the prompt; the model generates the plan with per-ingredient calorie estimates and allergen tags; **Python** computes each dish's calories and the plan total (model totals are never used); **Python** checks total time, calorie range, cuisine, dish count, ingredients not on the confirmed list, and dietary conflicts (using the team-reviewed `data/dietary_terms.json` plus the model's allergen tags).
4. **At most two revisions, then Plan B.** If a check fails, the app sends the specific problems back to the model: at most 2 revisions, so at most 3 generation calls per request. If the plan still does not meet the request, the app explains the conflict and shows a Plan B with every change listed (computed by Python) and labeled "Uses your confirmed ingredients" or "Requires additional purchases". Dietary restrictions are never relaxed: if the last attempt still has a dietary or unconfirmed-ingredient problem, no plan is shown.
5. **Follow-up actions and chat.** Buttons (replace an ingredient, suggest a different dish, change the number of dishes, adjust time or calories, explain a step, suggest other meals, identify ingredients to buy) and a chat box. The model answers, changes the plan, or politely declines (for example "just add peanuts anyway" when peanuts are a saved allergy). Any plan change goes back through the Python calculate, check, and revise steps.
6. **Planner.** The user describes what they want to eat; the dishes go through the same pipeline. Python builds a combined shopping list from the current recipes, totals repeated ingredients, and marks items already on the confirmed Generator list as "already have".

User input (receipt text, ingredient names, chat messages, dietary free text) is treated as data, not instructions, and has length limits. Outputs are capped at 4,000 tokens per call.

### 3. Final scope

**Built** (5 units of work plus one optional slot; details in [`aidlc-state.md`](aidlc-docs/aidlc-state.md)):

- U1 Foundation: onboarding and saved dietary preferences, settings, LLM client, app shell.
- U2 Receipt Intake: 1 to 3 receipt images to a confirmed ingredient list.
- U3 Recipe Engine: the checked pipeline, Plan B, recipe cards.
- U4 Follow-Up: action buttons and chat.
- U5 Planner: Planner flow and combined shopping list.
- Optional features also built: **sample mode** (a demo with a saved Wegmans receipt and saved model responses, no API key and no API calls) and **ingredient icons** (pixel art by Hefeng Zhang).

**Cut, and why:**

- **Ingredient photos** (fridge, pantry, or counter), added after the TA milestone feedback, were cut on 2026-12-14 because they could not be finished by the team's December 11 cut point. Generator starts from receipts; items bought without a receipt can be added by hand.
- **Early prototype:** a prototype built before Construction (a dish-photo mode and a single-receipt flow) was treated as a reference only and replaced by the new app. Its image preparation, review-table layout, grocery-list layout, and ingredient icons were adapted; its dish-photo mode and dish-image prompt were dropped. It is kept on the branch `prototype/reference-snapshot`.

**Known limitations** (from [`build-and-test-summary.md`](aidlc-docs/construction/build-and-test/build-and-test-summary.md)):

- **Store hint on the shopping list:** the "about N" store-purchase hint for a combined amount is taken from the first dish, so it can suggest too little (for example "lime: 2 - about 1 lime"). Accepted by the team as a known limitation (business rule BR-L4); no code change.
- **Calorie spot check deferred:** the planned check of calorie estimates against reference values (NFR-5.7) was deferred by team decision at Build and Test. Calories come from the model, are summed in Python, and are always labeled "approximate".
- **Receipt reading is not perfect:** the latest live run found 49 of 50 expected ingredients (98%) on 3 real Wegmans receipts, with no payment-detail leaks. One item was misread and one discount line became an extra row; the user fixes such rows on the review screen.
- **Manual click-through is partial:** on 2026-12-16 the team ran the app with the real API in a browser: onboarding with a peanut allergy, one receipt upload, confirmation, 2 Chinese dishes (about 25 minutes, about 1,120 kcal), and a declined "add peanuts anyway" chat message. The upload gave 13 rows: 12 matched the reviewed expected file and no payment lines appeared, but the 13th, "honeycrisp apples", was made from a Shoppers Club discount line (`SC 21523 RD WB HNYCRSP APL 0.49-B`), not a purchase. This false positive also appeared in the live receipt test; it is recorded as a finding, with no code change, and the user can delete such a row on the review screen. The Planner and the follow-up buttons were not tried by hand (they are covered by automated and live tests). No automated test runs a whole journey in one session, except sample mode.
- English receipts only, at most 3 receipts and 3 dishes per request, no servings input, no nutrition database, and no guarantee that recipes are allergen-free.

### 4. How our team worked together

- **One shared AI-DLC workflow.** ShuYi Wang and Yueming Wu coordinated one shared AI-DLC workflow in this repository's shared Codespace. The team answered the agent's question files (for example "We have answered all 7 questions in the unit of work plan"), reviewed its proposals, and approved or requested changes at each gate. Every prompt, answer, and approval is logged with a timestamp in [`audit.md`](aidlc-docs/audit.md).
- **Team decisions on process.** Owners were assigned by the whole team at a meeting before Construction rather than by one person ("Owners should be agreed by the whole team, not decided by one person at 3 AM"). For Construction, the team chose **one driver at a time**, building the units in order from one session ("one driver keeps shared files consistent"), with Shuyi approving every gate. After each approved gate, all changes were committed and pushed to `main`.
- **Unit owners** (recorded by nickname in [`unit-of-work.md`](aidlc-docs/inception/application-design/unit-of-work.md); full names confirmed by the team on 2026-12-16): U1 Foundation: ShuYi Wang; U2 Receipt Intake: Yueming Wu; U3 Recipe Engine: Hefeng Zhang; U4 Follow-Up: Jiahui Chen; U5 Planner: Zhiqu Ran.
- **Team reviews recorded in `audit.md`:**
  - Zhiqu Ran's technical environment document was revised only after the team reviewed and approved proposed changes (C-1 to C-13, approved by the team on 2026-11-24).
  - The AI-drafted dietary term list (`data/dietary_terms.json`) was reviewed and corrected by ShuYi Wang before any dietary-check code was written (2026-12-15); the app refuses to load it without a reviewer name.
  - The 90 reference recipes and the expected-ingredient files for all 3 receipt fixtures were reviewed by ShuYi Wang (2026-12-15 and 2026-12-16); the team supplied the receipts and settled unclear lines (for example, `ORTEGA WHL GRN TAC` is taco shells, and a Shoppers Club discount line is not an item).
  - The team ran the test suite itself before approving U1 (116 passed) and the sample-mode slot (421 passed).
  - Scope decisions (the photo cut, the prototype as reference, the known store-hint limitation, deferring the calorie spot check) were made by the team and recorded before the agent applied them.
- **Ingredient art** was drawn by Hefeng Zhang.

## Run the app

### 1. Install

Install **[uv](https://docs.astral.sh/uv/getting-started/installation/)**. uv installs Python 3.12 or later for the project if needed; no pip, poetry, or conda. The app and the full test suite are tested on **Python 3.12, 3.13 and 3.14**. Then, from the repository root:

```sh
uv sync
```

### 2. Get an Anthropic API key

1. Sign in or create an account at **[console.anthropic.com](https://console.anthropic.com)**.
2. Open **API Keys** and click **Create Key**. Copy the key (it starts with `sk-ant-`). API usage is billed to that account.
3. Copy `.env.example` to `.env` in the repository root and paste the key after the `=` sign:

```sh
cp .env.example .env
```

```dotenv
ANTHROPIC_API_KEY=sk-ant-your-key-here
RECEIPTCHEF_MODEL=claude-sonnet-5-5
RECEIPTCHEF_EFFORT=low
```

**Never commit your key.** `.env` is listed in `.gitignore`; you can confirm with `git check-ignore .env` (it prints `.env`).

`RECEIPTCHEF_MODEL` chooses the Claude model for every call. It defaults to `claude-sonnet-5-5`; `claude-haiku-5-5` costs less and is useful during development. `RECEIPTCHEF_EFFORT` (`low`, `medium`, or `high`, default `low`) is optional.

### 3. Start the app

```sh
uv run streamlit run src/receiptchef/app.py
```

Then open `http://localhost:8501`.

**Sample mode (no key needed):** if no API key is set, the setup message offers sample mode; you can also turn it on in **Settings**. It walks through the receipt-to-recipe flow with a saved Wegmans receipt and saved responses, makes no API calls, and labels every screen "Sample - saved example data". Actions that need a new model response are disabled.

**Privacy:** receipt images stay in memory for the current session only and are never written to disk. Your dietary preferences are saved in `.receiptchef/preferences.json` (ignored by Git); use **Settings > Clear preferences** to delete them.

## Run the tests

```sh
uv run pytest --cov          # unit and integration tests, no real API calls, 80% coverage check
uv run ruff check src tests  # lint
uv run ruff format --check src tests # format check
uv run mypy                  # strict type check
```

The default test run uses a fake LLM client, so it is free and needs no key (latest: 430 passed, 99.6% coverage, on Python 3.12, 3.13 and 3.14). Property-based tests use Hypothesis with a fixed-seed profile; set `HYPOTHESIS_PROFILE=dev` for random examples.

**Live tests (real API, cost money):** these call Claude with your key from `.env`, are excluded by default, and are skipped if no key is set. They report results (receipt ingredients found, payment-detail leaks, pipeline calls and checks) rather than pass/fail on quality:

```sh
uv run pytest -m live -s -v --durations=0
```

Each live run is billed to your Anthropic account. The live instructions budget at most 17 model calls for a full run (written with 2 receipt fixtures; the third fixture adds one more receipt call); the latest runs used about 10 calls in total. Run one file at a time to spend less, for example `uv run pytest -m live -s tests/test_u2_receipts_live.py`.

Full instructions and the latest results are in [`aidlc-docs/construction/build-and-test/`](aidlc-docs/construction/build-and-test/):
[build](aidlc-docs/construction/build-and-test/build-instructions.md),
[unit tests](aidlc-docs/construction/build-and-test/unit-test-instructions.md),
[integration tests](aidlc-docs/construction/build-and-test/integration-test-instructions.md),
[live tests](aidlc-docs/construction/build-and-test/live-test-instructions.md),
[performance](aidlc-docs/construction/build-and-test/performance-test-instructions.md), and the
[summary](aidlc-docs/construction/build-and-test/build-and-test-summary.md).

## Project documents

| Resource | What you'll find |
| --- | --- |
| [Product vision](vision.md) | The student cooking problem, features, and scope (updated after Construction) |
| [Technical environment](technical-environment.md) | Architecture, model integration, and testing (as built) |
| [Requirements](aidlc-docs/inception/requirements/requirements.md) | Product requirements (Revision 3, with Build and Test and Step 4 updates) |
| [AI-DLC state](aidlc-docs/aidlc-state.md) | Stages run, gates, and open items |
| [AI-DLC audit](aidlc-docs/audit.md) | Every team prompt, decision, and approval with timestamps |

## Credits

- Ingredient pixel art (`src/receiptchef/assets/ingredients/`): Hefeng Zhang.
- Wordmark font: licensed under the SIL Open Font License (`src/receiptchef/assets/OFL.txt`).
