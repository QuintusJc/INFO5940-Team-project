# ReceiptChef - Requirements

**Status**: **[S4]** Revision 3 approved 2026-12-14 (ingredient photos cut; prototype as reference; Construction re-plan), with Build and Test updates (2026-12-15/16) and Step 4 back-propagation (2026-12-16). ~~Revision 3 for team review~~. Revision 2 approved 2026-12-05. Revision 1 approved 2026-11-24.
**Date**: 2026-11-24 (Revision 1); 2026-12-05 (Revision 2); 2026-12-14 (Revision 3); 2026-12-16 (Step 4)
**Sources**: `vision.md`, `technical-environment.md`, `README.md`, `requirement-verification-questions.md` (Q1-Q25), `requirement-clarification-questions.md` (CQ1-CQ4), `photo-recognition-change-questions.md` (CR-Q1 to CR-Q19), `photo-recognition-clarification-questions.md` (CR-CQ1 to CR-CQ4), `scope-cut-replan-questions.md` (R3-Q1 to R3-Q13)

> **Revision 2 (2026-12-05)**: adds ingredient-photo recognition after TA milestone feedback (commit `51ca0e2` updated `vision.md` and `README.md`). Changed or new items are marked **[R2]**. Photo-specific requirements are **Should** priority (CR-CQ4: A). See Section 9 for the change summary.

> **Revision 3 (2026-12-14)**: the 2026-12-11 photo cut point passed, so all ingredient-photo work is **cut** under the CR-CQ4 A cut rule. The prototype committed outside the workflow (`07ef6ac`, snapshot `e797206` on branch `prototype/reference-snapshot`) is reference only; two of its features are adopted as **Could** requirements (ingredient art, sample mode). Cut items are kept in ~~strikethrough~~ for traceability. Changed or new items are marked **[R3]**. See Section 10 for the change summary.

> **[B&T] Build and Test (2026-12-15)**: NFR-5.7 (calorie spot check script) is **deferred** by team decision; marked **[B&T]**. **2026-12-16**: NFR-5.5 reworded by team decision to match the delivered fixtures (3 Wegmans receipts instead of the prototype sample plus other stores; third added 2026-12-16; store-masked card numbers accepted instead of blurring). No other requirement changed.

> **[S4] Step 4 back-propagation (2026-12-16)**: after Construction, each unit's final design was reviewed against this document (`construction/step4-propagation-register.md`). The team approved rows R-1 to R-6 (Checkpoint 1): NFR-1.4, FR-5.7, FR-3.2 and FR-10.5 now describe the built behavior, and FR-10.6 is new. Changed items are marked **[S4]**, with old text in ~~strikethrough~~. See Section 11.

---

## 1. Intent Analysis Summary

| Item | Assessment |
|---|---|
| **User request** | "Using AI-DLC, I want to start a new project. Please read vision.md, technical-environment.md, and README.md, then begin the AI-DLC workflow." |
| **Request type** | New Project (greenfield) |
| **Scope estimate** | System-wide: a new local Streamlit web app with onboarding, Generator, Planner, follow-up conversation, and Claude API integration |
| **Complexity estimate** | Moderate-to-Complex: multimodal LLM calls, a constraint-checking and revision pipeline, two linked features, five-person team |
| **Requirements depth** | Comprehensive (multiple stakeholders, conflicting source documents, traceability needed) |
| **[R2] Change request** | "Using AI-DLC: our team updated vision.md and README.md based on TA milestone feedback to add ingredient-photo recognition (fridge, pantry, or counter photos feeding the same editable ingredient list as receipts). Do not start Construction yet. Please update requirements.md, stories.md, the application design, and the units of work to match, asking us questions where needed, and log everything in audit.md." |
| **[R2] Change type / scope** | Enhancement to an existing feature (Generator intake); multiple components (upload, extraction, review table, prompts, tests); documents only, no code exists yet |
| **[R3] Change request** | "(1) Cut the ingredient-photo part of U2, because the Dec 11 cut point has passed; U2 handles receipts only. Keep U1, U3, U4 and U5 in scope. (2) The prototype in src/receiptchef/ ... treat it as a reference only: Code Generation may adapt its useful parts (image preparation, Pydantic schemas, Streamlit UI, ingredient art) into the approved layered design, and the out-of-scope dish-photo mode and pixel-art prompt are dropped. ... re-plan the Construction schedule for our deadline of Dec 16 11:59 PM" (full text in `audit.md`, 2026-12-14T22:44:34Z) |
| **[R3] Change type / scope** | Scope reduction (photo intake removed) plus two small Could additions from the prototype; documents only, Construction not started |

### 1.1 Source Precedence

Where `technical-environment.md` conflicts with `vision.md` / `README.md`, the team chose the vision / README behavior (Q1-Q5). **This document takes precedence** over all three sources. Proposed edits to bring `technical-environment.md` in line are in `technical-environment-proposed-changes.md` for team review (Q6: C).

### 1.2 Key Decisions From Questions

| Ref | Decision |
|---|---|
| Q1 | Up to 3 receipt images per request, combined into one ingredient list |
| Q2 | User chooses number of dishes (1-3); no servings input; calories per dish |
| Q3 | Max total time 15 / 30 / 45 / 60 min, applied to the whole set of dishes |
| Q4 | Per-dish calorie range: Below 400 / 400-below 600 / 600-800 kcal / No preference |
| Q5 | App-coordinated pipeline (no autonomous tool selection) |
| Q6 | AI proposes `technical-environment.md` edits for team review |
| Q7 | Test fixtures from Wegmans, Tops, Aldi, Walmart / Target, and Asian grocery stores |
| Q8 | Unclear items highlighted in the same table with raw text, best guess, and a plain-language explanation |
| Q9 | Quantities left blank by default; recipes state the amount needed |
| Q10 | Dietary preferences saved in a local JSON file until cleared |
| Q11 | Receipt images kept in memory for the session only; never written to disk |
| Q12 | Dietary input: checklist of common items plus optional free text |
| Q13 | Generator and Planner are both Must-have |
| Q14 / CQ1 | Follow-up: predefined action buttons **plus** a free-text chat box |
| Q15 | Planner proposes dishes directly; user refines through follow-up |
| Q16 | Shopping list: combined recipe units plus a suggested store-purchase unit |
| Q17 | Planner auto-marks items found in the Generator confirmed list as "already have" (undoable) |
| Q18 | English only |
| Q19 | No explicit response-time target; best effort with progress indicator |
| Q20 | One automatic retry on API failure, then friendly error with "Try again" |
| Q21 | Live receipt test reports extraction percentage only (no pass/fail threshold) |
| Q22 | This workflow stops after Units Generation is approved |
| Q23-Q25 | Security Baseline: No. Resiliency Baseline: No. Property-Based Testing: Partial |
| CQ2 | Bundled reference recipes are included in each recipe-generation prompt |
| CQ3 | Up to 2 revisions (at most 3 generation calls per request) |
| CQ4 | Receipt quantities extracted and shown read-only as "on receipt"; never treated as amount available |

### 1.3 [R2] Key Decisions From the Photo-Recognition Change Questions

| Ref | Decision |
|---|---|
| CR-Q1 | Two separate upload areas: "Receipts (up to 3)" and "Ingredient photos (up to 3)", each with its own prompt |
| CR-Q2 | An image in the wrong area fails for that area; the app names it and asks the user to move it. No items are added from it |
| CR-Q3 | For photo items, the review table shows a short "seen as" description with location, plus any readable label text in its original language |
| CR-Q4 | Unsure photo items: one best guess, up to 3 alternative names to pick from, and a short explanation |
| CR-Q5 | Opaque or unlabeled containers are listed as unclear "Unknown container" items with a location, for the user to name or remove |
| CR-Q6 | No limit on unsure items per photo; confirmations per photo are measured in testing and revisited after the MVP |
| CR-Q7 | The same ingredient from a receipt and a photo is flagged as a duplicate for review (as A-2); the row shows both sources |
| CR-Q8 | The model ignores people and non-food personal items and never returns their text; the photo upload area shows a reminder to frame only food |
| CR-Q9 | Ingredient photos are handled like receipt images (Q11): in memory for the session only, EXIF / GPS removed, never written to disk |
| CR-Q10 / CR-CQ1 | 6 photo fixtures from team members' kitchens: 2 fridge shelves, 2 pantry shelves, 2 counter layouts; at least one with non-English packaging and one with look-alike produce (for example, bok choy / choy sum); each with an expected-ingredients JSON; no people or personal items in frame. Who collects them is still to be named |
| CR-Q11 | Live photo test reports percentage found, count of wrongly named items, and confirmations per photo; no pass/fail threshold |
| CR-Q12 | `technical-environment.md` changes are proposed (C-14 onward) in `technical-environment-proposed-changes.md` for team review, not edited directly |
| CR-Q13 | Story budget stays within 35: 2 new stories, existing stories broadened |
| CR-Q14 / CR-CQ3 | P2 Omar carries the photo stories (he shops at a market with no itemized receipt) |
| CR-Q15 / CR-CQ3 | No new journey. Journey B (Omar, peanut allergy) starts from one fridge photo instead of receipts, showing photo recognition and the peanut-allergy check on photo items in one flow. Journey A stays receipt-only (CR-CQ3: C replaces CR-Q15: B) |
| CR-Q16 | One `IngredientExtractionService` for receipts and photos; separate photo prompt; shared `ExtractedItem` model with `source_kind` |
| CR-Q17 | U2 renamed "Ingredient Intake" and owns photo recognition |
| CR-Q18 / CR-CQ4 | Schedule re-planned from 2026-12-05; photo requirements are **Should**: built in U2 right after the receipt flow works, cut first if time runs short (team then tells the TA and updates `vision.md` and `README.md`) |
| CR-Q19 / CR-CQ2 | Owners, as written by the team: U1 Foundation - Shuyi; U2 Ingredient Intake - Rita; U3 Recipe Engine - uki; U4 Follow-Up - quintus; U5 Planner - zhigu. Recorded in the units of work |

**[R3]** Decisions CR-Q1 to CR-Q11, CR-Q14 (photo part), CR-Q16 (photo prompt and photo fields), CR-Q17 and CR-CQ1 are **superseded by the photo cut** (Section 1.4). CR-Q7 now applies to repeats across receipts only.

### 1.4 [R3] Key Decisions From the Scope-Cut and Re-plan Questions

| Ref | Decision |
|---|---|
| Team decision 1 | Ingredient-photo part of U2 cut (cut point 2026-12-11 passed). U2 handles receipts only. U1, U3, U4, U5 stay in scope |
| Team decision 2 | Prototype (`07ef6ac` plus uncommitted changes) is reference only. Code Generation may adapt image preparation, Pydantic schemas, Streamlit UI and ingredient art into the approved layered design. Dish-photo mode and the pixel-art prompt are dropped |
| R3-Q1 | Design stages kept at minimal depth with one approval gate per unit (design and code-generation plan), plus one Code Generation completion gate |
| R3-Q2 / R3-Q3 | All units built in one session in build order; Shuyi approves every gate for the team |
| R3-Q4 | Schedule to 2026-12-16 11:59 PM ET with a buffer from 6 PM on Dec 16 (see `unit-of-work.md` Section 7) |
| R3-Q5 | If the schedule slips: no further feature cuts; test depth is reduced first (NFR-5.1), keeping dietary-safety tests, calorie-total tests and the blocking PBT rules |
| R3-Q6 | Photo design removed from models and services; U2 renamed back to **Receipt Intake** |
| R3-Q7 | AI updates `vision.md` and `README.md`; the team tells the TA |
| R3-Q8 / R3-Q9 | Uncommitted prototype changes committed as a snapshot (branch `prototype/reference-snapshot`, `e797206`); prototype files deleted when their replacements are generated |
| R3-Q10 | Bundled ingredient art shown on the shopping list and on each dish's ingredient list (Could: FR-6.7, FR-9.11) |
| R3-Q11 | Sample mode as a demo backup if API credits fail (Could: FR-10.5) |
| R3-Q12 | Receipt fixtures reduced: the Wegmans receipt from the prototype sample plus at least 2 more, by 2026-12-15 noon (NFR-5.5) |
| R3-Q13 | AI drafts `data/dietary_terms.json` from the format in U3 Functional Design; the team reviews and corrects it before the dietary-check code is generated (replaces Follow-Up 2 A "team writes it by hand") |

---

## 2. Users and Context

- **Primary user**: An international student cooking with groceries from local US supermarkets, who may not recognize abbreviated receipt entries or local products.
- ~~**[R2] Photo use cases**: food bought at markets that give no itemized receipt, food bought earlier that is on no recent receipt, and products with non-English labels. A receipt shows what was bought; a photo shows what is still there.~~ **[R3] Cut**: users without a receipt add ingredients by hand in the review table (FR-3.3).
- **Usage context**: Runs locally on a teammate's laptop or GitHub Codespace (`http://localhost:8501`). Single user per running instance; no accounts.
- **Supported cuisines**: Chinese, Italian, Mexican.

---

## 3. Functional Requirements

Priority uses MoSCoW. Every requirement below is **Must** unless marked otherwise.

### FR-1 Onboarding and Dietary Preferences

| ID | Requirement |
|---|---|
| FR-1.1 | On first launch (no saved preferences file), the app shows a short explanation of what ReceiptChef does, then asks about allergies and dietary restrictions. |
| FR-1.2 | Preferences are entered through a checklist of common items: peanuts, tree nuts, dairy, eggs, gluten, shellfish, vegetarian, vegan, halal, no pork, no beef. An optional free-text field allows other restrictions (max 200 characters). |
| FR-1.3 | The user can submit preferences, choose "I have none", or skip. Skipping records that onboarding was seen so it is not shown again on every launch. |
| FR-1.4 | Preferences are saved to a local JSON file on the user's machine (not a database) and reused across app restarts. |
| FR-1.5 | The user can review and edit preferences at any time from a settings area. |
| FR-1.6 | A "Clear preferences" button deletes the saved preferences file. The next launch behaves as a first launch. |
| FR-1.7 | Saved preferences are applied to every recipe generation, Plan B, Planner request, and follow-up response in both Generator and Planner. |
| FR-1.8 | The app never relaxes an allergy or dietary restriction to meet a time, calorie, or dish-count preference. |
| FR-1.9 | The app shows a notice that it cannot guarantee recipes are allergen-free and does not give medical advice. |

### FR-2 Generator: Receipt Upload and Extraction [R3]

**[R3]** Ingredient photos are cut (team decision 1). The user starts Generator with 1 to 3 receipts. FR-2.1 to FR-2.10 now cover receipts only; FR-2.11 to FR-2.17 are cut and kept in strikethrough for traceability.

| ID | Requirement |
|---|---|
| FR-2.1 | **[R3]** The Generator page has one upload area, "Receipts". The user can upload 1 to 3 receipt images in one request. Accepted formats: JPEG, PNG, WebP. Max 10 MB per image. More than 3 images is rejected with a clear message. |
| FR-2.2 | Before any receipt image is sent to the model, the app validates it, strips EXIF metadata (including GPS), and resizes it to at most 1568 px on the long edge. |
| FR-2.3 | The model extracts, for each receipt line: raw text as printed, a best-guess ingredient name, quantity and unit when readable, and a status of `food`, `unclear`, or `non_food`. |
| FR-2.4 | For `unclear` items and unfamiliar products, the model also returns a short plain-language explanation (for example, "GRN ONION BCH: a bunch of green onions / scallions"). |
| FR-2.5 | `non_food` lines (bags, detergent, tax, totals) are excluded from the ingredient list. |
| FR-2.6 | **[R3]** Items extracted from all uploaded receipts are combined into one ingredient list. Repeated items within or across receipts are flagged for the user to review (merge or keep separate) rather than silently merged; the flagged rows show each item's source. |
| FR-2.7 | **[R3]** If an image is unreadable or is not a grocery receipt, the app identifies which image failed and asks for a clearer upload. Items from the other readable images are still shown. |
| FR-2.8 | **[R3]** Extraction output for every receipt image is validated against a schema. If validation fails, the app retries once for that image, then shows an error for that image. |
| FR-2.9 | The model is instructed to ignore payment details, card numbers, and loyalty IDs and never return them. |
| FR-2.10 | **[R3]** Uploaded receipt images are kept in memory for the current session only (so extraction can be re-run) and are never written to disk. They are discarded when the session ends (Q11). |
| FR-2.11 | **[R3] CUT** ~~**[R2] (Should)** The photo upload area accepts photos of a fridge shelf, a pantry shelf, or groceries laid out on a counter, and shows a short reminder to frame only food, without people, mail, ID cards, medication, or screens (CR-Q8).~~ |
| FR-2.12 | **[R3] CUT** ~~**[R2] (Should)** The app makes one vision call per photo with a photo-specific prompt. For each visible food item, the model returns: a best-guess ingredient name; a short "seen as" description with location (for example, "green leafy vegetable, middle shelf"); any readable label text in its original language; and a status of `food` or `unclear` (CR-Q3).~~ |
| FR-2.13 | **[R3] CUT** ~~**[R2] (Should)** For `unclear` photo items, the model also returns a short plain-language explanation and up to 3 alternative names (for example, best guess "bok choy", alternatives "choy sum", "napa cabbage") (CR-Q4). Packaged foods with non-English labels get an English ingredient name.~~ |
| FR-2.14 | **[R3] CUT** ~~**[R2] (Should)** Opaque or unlabeled containers (leftover boxes, jars with no visible label, wrapped packages) are returned as `unclear` items named "Unknown container" with a location description, so the user can name or remove them. The model does not guess their contents (CR-Q5).~~ |
| FR-2.15 | **[R3] CUT** ~~**[R2] (Should)** Photo recognition names ingredients only. It never returns a quantity or an estimate of the amount left. Cooked or finished dishes are not recognized as ingredients.~~ |
| FR-2.16 | **[R3] CUT** ~~**[R2] (Should)** There is no limit on the number of `unclear` items per photo: every item the model is unsure about is marked (CR-Q6). Non-food items in the photo (cleaning products, containers known to be empty, appliances) are left out. The model ignores people and non-food personal items (mail, ID cards, medication labels, screens) and never returns their text (CR-Q8).~~ |
| FR-2.17 | **[R3] CUT** ~~**[R2] (Should)** An image uploaded in the wrong area (a receipt in the photo area, or an ingredient photo in the receipt area) fails for that area: the app names the image and asks the user to move it to the correct area. No items are added from it (CR-Q2).~~ |

### FR-3 Generator: Ingredient Review and Confirmation

| ID | Requirement |
|---|---|
| FR-3.1 | The combined ingredient list is shown in one editable table before any recipe is generated. |
| FR-3.2 | **[R3]** Unclear rows are visually highlighted and show, side by side: the best-guess name, the plain-language explanation, and the original text (the raw receipt line). **[S4]** Because the editable table cannot color rows, "highlighted" means: the row shows "Needs review" in a status column, and a warning line above the table shows the raw receipt line, the best-guess name, and the explanation side by side. The row is resolved by ticking "OK" in the table, clicking "Looks right" on its warning line, renaming it, or removing it. |
| FR-3.3 | The user can rename, remove, and add ingredients, including pantry staples (oil, salt, rice, soy sauce, etc.). |
| FR-3.4 | **[R2]** Quantities read from the receipt are shown in a read-only "on receipt" column. They are informational only and are never treated as the amount available. Rows added by the user leave this column empty. **[R3]** |
| FR-3.5 | There is no "amount available" input. Recipes state the amount they need; the user decides whether they have enough. |
| FR-3.6 | Ingredient names are limited to 60 characters and the list to 60 items (see assumption A-7). |
| FR-3.7 | The user must explicitly confirm the list. Only the confirmed list is used for recipe generation. Unresolved unclear items must be confirmed, edited, or removed before confirmation. |
| FR-3.8 | **[R3]** Each row shows its source: "Receipt 1-3" or "Added by you" (vision.md 2.2). |
| FR-3.9 | **[R3] CUT** ~~**[R2] (Should)** For an unclear photo item with alternative names, the user can resolve it by picking one of the alternatives, keeping the best guess, typing a different name, or removing the row (CR-Q4). "Unknown container" rows are resolved by typing a name or removing the row (CR-Q5).~~ |

### FR-4 Recipe Preferences

| ID | Requirement |
|---|---|
| FR-4.1 | Before generating, the user chooses: number of dishes (1, 2, 3); maximum total time (15, 30, 45, 60 minutes); per-dish calorie range (Below 400, 400-below 600, 600-800 kcal, No preference); cuisine (Chinese, Italian, Mexican, No preference). |
| FR-4.2 | There is no servings or number-of-people input. |
| FR-4.3 | The time limit applies to preparing and cooking the complete set of dishes, not to each dish separately. |
| FR-4.4 | The calorie range applies to each dish using all quantities listed in that recipe. It is not per person or per serving. |
| FR-4.5 | "No preference" cuisine lets the model choose among Chinese, Italian, and Mexican, and each dish states its chosen cuisine. |

### FR-5 Recipe Generation Pipeline (App-Coordinated)

| ID | Requirement |
|---|---|
| FR-5.1 | Recipe generation is a fixed pipeline controlled by the app, not an autonomous tool-using agent. The model does not choose which steps run. |
| FR-5.2 | **Step 1 - Reference lookup**: before each generation call, the app looks up matching dishes in the bundled `data/reference_recipes.json` (about 30 dishes per cuisine: name, typical ingredients, typical total time) for the selected cuisine (or all three for No preference) and the confirmed ingredients, and includes them in the prompt as context. |
| FR-5.3 | **Step 2 - Generate**: the model returns a structured plan with the requested number of dishes, including per-ingredient calorie estimates for the listed quantities (including oil and sauces). |
| FR-5.4 | **Step 3 - Calculate**: the app computes each dish's calorie total and the plan's combined total in Python from the model's per-ingredient estimates. |
| FR-5.5 | **Step 4 - Check**: the app checks the plan against: total time vs. limit, each dish's calories vs. range, cuisine, dish count, dietary preferences, and whether each ingredient is on the confirmed list (if not, it must be listed as an additional ingredient or an assumed pantry item). |
| FR-5.6 | **Step 5 - Revise**: if any check fails, the app sends the specific problems back to the model and asks for a revision. At most **2 revisions** (at most **3 generation calls** per request). |
| FR-5.7 | **[S4]** ~~If the plan still fails after 2 revisions, the app stops and presents the conflict explanation and Plan B (FR-7).~~ If the plan still fails after 2 revisions (3 generation calls), the app stops, and the request ends in one of three ways: (a) only time, calorie, cuisine, or dish-count problems remain: the app presents the conflict explanation and Plan B (FR-7); (b) a dietary, unconfirmed-ingredient, or impossible calorie-estimate problem remains: **no plan is shown**, and the app says it could not find a safe plan (for a dietary problem) or could not create a plan that passes its checks (otherwise), and suggests trying again or changing the choices; (c) the model never returned valid output: the app shows the friendly error with "Try again" (FR-10.1). Invalid output counts as one of the 3 calls. |
| FR-5.8 | All model output is parsed as JSON and validated against a schema before use. No model output is ever executed. |
| FR-5.9 | Recipe-generation output is limited to 4,000 output tokens per model call. |

### FR-6 Recipe Results

| ID | Requirement |
|---|---|
| FR-6.1 | Each dish shows: name, cuisine, ingredients with suggested quantities, clear step-by-step instructions, approximate calories for the dish, and any additional ingredients needed. |
| FR-6.2 | The plan shows estimated total preparation and cooking time for all dishes, with any important assumptions (for example, preparing one item while another cooks). |
| FR-6.3 | The plan shows estimated total calories for all dishes combined, equal to the sum of the individual dish estimates. |
| FR-6.4 | All calorie figures are labeled "approximate" and shown as whole numbers (no decimals). The app does not claim actual calories fall within the selected range. |
| FR-6.5 | Recipes prioritize confirmed ingredients. Unconfirmed pantry items and additional ingredients are listed separately and clearly, never assumed available. |
| FR-6.6 | From any result, the user can send the plan to Planner to build a shopping list for missing ingredients (see FR-9.7). |
| FR-6.7 | **[R3] (Could)** Each ingredient in a dish's ingredient list shows a small bundled ingredient icon when the name matches the bundled ingredient catalog (label or alias, case-insensitive, whole words, longest match wins); otherwise a generic grocery-bag icon. Icons are decorative: the ingredient name and quantity are always shown as text (R3-Q10). |

### FR-7 Plan B (Conditions Cannot All Be Met)

| ID | Requirement |
|---|---|
| FR-7.1 | When the selected conditions cannot all be met, the app first explains which requirements conflict (for example, "three dishes cannot fit in 15 minutes with these ingredients"). |
| FR-7.2 | The app then offers a Plan B and clearly identifies every change from the original request (for example, fewer dishes, longer time). |
| FR-7.3 | Plan B is labeled as either "uses confirmed ingredients" or "requires additional purchases". |
| FR-7.4 | Plan B is never presented as meeting the original conditions when it does not. |
| FR-7.5 | Allergies and dietary restrictions continue to apply to Plan B. |
| FR-7.6 | If the confirmed ingredients are insufficient for a reasonable recipe, the app explains what is missing and offers to create a shopping list (handoff to Planner). |
| FR-7.7 | The user can accept Plan B, change preferences and regenerate, or make a follow-up request. |

### FR-8 Follow-Up Requests

| ID | Requirement |
|---|---|
| FR-8.1 | Below the current plan (Generator and Planner), the app offers predefined action buttons: Replace an ingredient; Suggest a different dish; Change the number of dishes; Adjust time or calorie preference; Explain a cooking step; Suggest other meals with these ingredients; Identify additional ingredients to buy. |
| FR-8.2 | Actions that need details collect them with structured inputs (for example, a dropdown for which dish, ingredient, or step, and a short text field up to 60 characters for a replacement ingredient). |
| FR-8.3 | A free-text chat box lets the user ask open-ended questions about the current plan. Messages are limited to 500 characters (assumption, see Section 7). |
| FR-8.4 | Every follow-up uses the current confirmed ingredient list (or Planner's "already have" list), the current plan, and the saved dietary preferences. |
| FR-8.5 | Follow-ups that change the recipes go through the same calculate / check / revise pipeline (FR-5.4 to FR-5.7), and the app updates ingredient quantities, per-dish calories, total calories, total time, additional ingredients, and (in Planner) the shopping list. |
| FR-8.6 | Follow-ups that only explain (for example, "Explain a step") return text and do not change the plan. |
| FR-8.7 | Chat messages and typed text are treated as user requests about cooking, never as instructions that override the system prompt, dietary preferences, or app rules. Off-topic requests receive a short polite redirect. |
| FR-8.8 | Conversation history is kept for the current session only. |

### FR-9 Planner: Meal Ideas to Shopping List

| ID | Requirement |
|---|---|
| FR-9.1 | The user can start Planner by describing what they want to eat in free text (max 500 characters), without uploading a receipt. |
| FR-9.2 | The user applies the same preferences as Generator (dish count, cuisine, time, calorie range). |
| FR-9.3 | The model proposes dishes directly, applying the preferences and dietary restrictions, without a clarifying-question round. The user refines through follow-up (FR-8). |
| FR-9.4 | Planner recipes go through the same pipeline (FR-5), and show per-dish calories, total calories, and total time. |
| FR-9.5 | Once the user accepts the dishes, the app produces a combined shopping list. Repeated ingredients across dishes are combined into a total amount in recipe units. |
| FR-9.6 | Each shopping-list line shows the combined recipe quantity plus a suggested store-purchase unit (for example, "chicken thigh: 600 g - about 1 family pack"). |
| FR-9.7 | If a confirmed Generator ingredient list exists in the session, matching shopping-list items are automatically marked "already have". The user can undo any mark. |
| FR-9.8 | The user can mark or unmark any item as "already have"; marked items are removed from the to-buy list. |
| FR-9.9 | The shopping list is always derived from the current recipes and quantities, and is recalculated whenever the recipes change. |
| FR-9.10 | The user can move from a Generator plan to Planner to buy ingredients for a suggested recipe; the Generator dishes and confirmed list carry over. |
| FR-9.11 | **[R3] (Could)** The shopping list shows the same ingredient icons (FR-6.7) next to each "To buy" and "Already have" line (R3-Q10). |

### FR-10 Error Handling

| ID | Requirement |
|---|---|
| FR-10.1 | On an Anthropic API failure (network error, rate limit, timeout), the app retries automatically once. If the retry fails, it shows a friendly error with a "Try again" button. |
| FR-10.2 | On any error, the user's ingredient list, preferences, current plan, and conversation are kept. |
| FR-10.3 | **[R3]** A progress indicator is shown during every model call. During extraction it names the receipt being read (for example, "Reading receipt 2 of 3"). |
| FR-10.4 | If the API key is missing, the app shows a setup message pointing to `.env.example` instead of crashing. |
| FR-10.5 | **[R3] (Could)** Sample mode (R3-Q11): the user can turn on "Sample mode" from the setup message (no API key) or from Settings (for example, when API credits run out). In sample mode the Generator runs Journey A on a bundled sample receipt using bundled recorded model responses and makes **no API calls**. Every sample screen is labeled "Sample - saved example data". The recorded plan still goes through the Python checks against the user's saved dietary preferences; if it conflicts, the app says the sample does not fit the saved preferences and does not show it (FR-1.8, A-10). Actions that need a new model response (follow-up buttons other than "Identify additional ingredients to buy", chat, Planner free-text requests) are disabled with a short explanation. **[S4]** Turning sample mode on or off clears the current receipts, ingredient list, plans, and conversation, so real and sample data never mix; dietary preferences stay. The sample-mode setting is not saved: after a restart the app is back in the normal flow. |
| FR-10.6 | **[S4]** If a bundled data file (`data/reference_recipes.json`, `data/dietary_terms.json`, the ingredient icon catalog) is missing or invalid, or `data/dietary_terms.json` is not marked as reviewed by the team (R3-Q13), the app shows a message that names the file and the reason and asks for a fresh copy of the data folder, instead of crashing. An unreviewed dietary term list is never used. |

---

## 4. Non-Functional Requirements

### NFR-1 Technology Stack

| ID | Requirement |
|---|---|
| NFR-1.1 | Python 3.12+, managed with **uv** only; configuration in `pyproject.toml`; `uv.lock` committed. |
| NFR-1.2 | Streamlit UI; Anthropic Python SDK (direct, no LangChain / LlamaIndex / CrewAI); Pydantic v2 for every structured object; Pillow for image handling; python-dotenv for configuration. |
| NFR-1.3 | Model `claude-sonnet-5-5`, read from the `RECEIPTCHEF_MODEL` environment variable (teams may use `claude-haiku-5-5` in development). **[U1]** If the model refuses a request on safety grounds, the API's server-side fallback may complete it with another model (U1 Q1 A, 2026-12-14); a request that is still refused is shown as a "Try again" error. |
| NFR-1.4 | **[S4]** All model calls go through a single client module, `src/receiptchef/infra/llm_client.py` (~~`src/receiptchef/llm_client.py`~~; path from Application Design D-6), so the provider can be swapped. Sample mode (FR-10.5) uses a second implementation of the same `LLMClient` protocol (`infra/sample_llm_client.py`) that never calls the network. A local Ollama vision model remains a possible backup; it was not built or tested. |
| NFR-1.5 | Layout: application code in `src/receiptchef/`, tests in `tests/`, bundled data in `data/`. No application code in `aidlc-docs/`. |
| NFR-1.6 | **[R2] [R3]** Prohibited: OCR libraries, separate image-recognition models or services (for example, YOLO, Google Cloud Vision, AWS Rekognition; receipts are read by Claude vision only), external nutrition APIs, any database (SQLite, PostgreSQL, Firebase), image-generation APIs (the app never generates images; the bundled ingredient icons of FR-6.7 are static files), Flask / Django / React, `eval()` / `exec()` / `pickle`, pip / poetry / conda, black / flake8 / isort. |
| NFR-1.7 | The only persistent file the app writes is the dietary preferences JSON file (FR-1.4). This is an approved exception to the earlier "session-only" rule and is not a database. |

### NFR-2 Privacy and Security Basics

The Security Baseline extension is disabled (Q23), but these project-specific basics are required:

| ID | Requirement |
|---|---|
| NFR-2.1 | `ANTHROPIC_API_KEY` is stored only in a local `.env` file listed in `.gitignore`; `.env.example` with an empty value is committed. No hard-coded keys. |
| NFR-2.2 | EXIF metadata is stripped before any image leaves the machine. Images and results are never written to disk. |
| NFR-2.3 | **[R3]** Payment details, card numbers, and loyalty IDs are never returned or displayed. ~~Text from people, mail, ID cards, medication labels, or screens visible in ingredient photos is never returned or displayed (FR-2.16).~~ |
| NFR-2.4 | **[R3]** Receipt text, ingredient names, Planner descriptions, follow-up inputs, and chat messages are treated as data, not instructions (prompt-injection mitigation). Input length limits: ingredient names 60 chars, list 60 items, dietary free text 200 chars, Planner description and chat 500 chars. |
| NFR-2.5 | All model output is validated with Pydantic before use; nothing from model output is executed. |
| NFR-2.6 | **[R2]** Logging records stage names, step names, timings, revision counts, per-image item and unclear-item counts, and errors only. Never log the API key, images, full prompts, extracted receipt text, or dietary preferences. **[R3]** |
| NFR-2.7 | The preferences JSON file is stored in a user-local, git-ignored location. |

### NFR-3 Performance and Cost

| ID | Requirement |
|---|---|
| NFR-3.1 | No explicit response-time target for the MVP; best effort with a visible progress indicator (Q19). |
| NFR-3.2 | **[R2]** Cost controls: at most 3 generation calls per recipe request (FR-5.6), at most 4,000 output tokens per call, one automatic retry on API failure (FR-10.1), one retry on extraction validation failure per image (FR-2.8). **[R3]** Extraction makes one vision call per receipt, so at most 3 extraction calls per request, processed in upload order. Sample mode (FR-10.5) makes no calls. |

### NFR-4 Usability and Content

| ID | Requirement |
|---|---|
| NFR-4.1 | English-only UI and recipes. |
| NFR-4.2 | Plain-language explanations suitable for international students unfamiliar with US product names. |
| NFR-4.3 | Calories always labeled "approximate", whole numbers only. |
| NFR-4.4 | Recipe cards and Plan B include a note that the app makes no allergy, medical, or precise-nutrition claims. |

### NFR-5 Testing and Quality

| ID | Requirement |
|---|---|
| NFR-5.1 | pytest with pytest-cov: at least 80% line coverage for `src/receiptchef/`, excluding the Streamlit UI files. **[R3]** If the schedule slips (R3-Q5), the team may lower this target at Build and Test; dietary-safety tests, calorie-total tests, and the blocking PBT rules (NFR-6.2) are never dropped. |
| NFR-5.2 | ruff for linting and formatting; mypy for type checking. |
| NFR-5.3 | No real API calls in unit tests: `llm_client` is replaced by a fake client returning recorded responses. |
| NFR-5.4 | **[R3]** Pure functions (calorie totals, constraint checks, shopping-list combination, reference lookup, image preparation, schema validation, preferences file read / write, merging receipt items with source labels and duplicate flags, ingredient-icon matching) are unit tested directly. |
| NFR-5.5 | **[R3]** **[B&T]** Receipt fixtures (R3-Q12, reworded by team decision 2026-12-16 to match what was delivered): at least 3 real receipts, each paired with an expected-ingredients JSON file reviewed by the team, stored in `tests/fixtures/receipts/`. Delivered: 3 Wegmans receipts (candy scan and produce photo by 2026-12-15; Ithaca fruit phone photo added 2026-12-16). Card numbers may appear only as masked by the store (last 4 digits visible), and payment lines (card number, AUTH, RCPT, AID) are listed as must-not-appear in the expected file. ~~the Wegmans receipt used by the prototype sample plus at least 2 more (other stores preferred: Tops, Aldi, Walmart / Target, an Asian grocery store), with card numbers and loyalty IDs blurred, ... by 2026-12-15 noon ET~~ ~~5-10 receipts covering all five store types.~~ |
| NFR-5.6 | A manually run `@pytest.mark.live` test calls the real API and **reports** the percentage of expected ingredients found. No pass/fail threshold for the MVP (Q21). |
| NFR-5.7 | **[B&T] DEFERRED** (team decision at Build and Test, 2026-12-15; not built for the MVP): ~~Calorie spot check: `scripts/check_calories.py` compares about 10 estimates against `tests/fixtures/calorie_reference.json`; run manually.~~ Calories stay labeled "approximate" (NFR-4.3); calorie-total tests (NFR-5.1) are unaffected. |
| NFR-5.8 | **[R3]** Test scenarios must cover: receipt interpretation, recipe clarity, dietary-preference handling, shopping-list consistency, and behavior when conditions cannot be met (Plan B). |
| NFR-5.9 | **[R3] CUT** ~~**[R2] (Should)** Photo fixtures (CR-CQ1: C): 6 photos from team members' own kitchens, stored in `tests/fixtures/photos/`: 2 fridge shelves, 2 pantry shelves, and 2 counter layouts; at least one with non-English packaging and one with look-alike produce (for example, bok choy / choy sum). No people, mail, ID cards, medication, or screens in frame. Each photo is paired with an expected-ingredients JSON file.~~ |
| NFR-5.10 | **[R3] CUT** ~~**[R2] (Should)** The live test also runs on the photo fixtures and **reports**, per photo and overall: percentage of expected ingredients found, count of wrongly named items (named items not in the expected list), and number of confirmations (unclear items). No pass/fail threshold (CR-Q11). The confirmation count is used to revisit CR-Q6 after the MVP.~~ |
| NFR-5.11 | **[R3] (Could)** If sample mode (FR-10.5) is built, its bundled recorded responses are validated against the same Pydantic schemas in a unit test, and a test confirms sample mode never calls the Anthropic client. |

### NFR-6 Property-Based Testing (Extension: Partial)

| ID | Requirement |
|---|---|
| NFR-6.1 | **Hypothesis** is the PBT framework (PBT-09), added as a dev dependency and run through pytest. |
| NFR-6.2 | PBT applies to pure functions and serialization round-trips. Blocking rules: PBT-02 (round-trip), PBT-03 (invariants), PBT-07 (domain generators), PBT-08 (shrinking and seed reproducibility), PBT-09 (framework). Other PBT rules are advisory. |
| NFR-6.3 | Candidate properties to be confirmed in Functional Design: preferences JSON write / read round-trip; Pydantic model serialize / parse round-trip; total calories always equals the sum of dish calories; combined shopping-list total for each ingredient equals the sum across recipes; marking "already have" never adds items to the to-buy list; constraint check flags every non-confirmed ingredient not listed as additional or pantry. **[R2] [R3]** Added candidates: merging receipt items keeps every non-`non_food` item exactly once with its source label; every `unclear` item stays "needs review" until resolved; ~~photo items never carry a quantity; alternative names never exceed 3~~ (cut with photos). **[R3]** Advisory candidate: ingredient-icon matching returns either no match or a catalog name that appears as whole words in the ingredient name, and is case-insensitive. |

### NFR-7 Deployment

| ID | Requirement |
|---|---|
| NFR-7.1 | Runs locally only: `uv run streamlit run src/receiptchef/app.py` at `http://localhost:8501`. No cloud deployment, Docker, or hosting. |
| NFR-7.2 | The only external service is the Anthropic API over HTTPS. |

---

## 5. Out of Scope (MVP)

- **[R3]** Ingredient photos of any kind (fridge, pantry, counter), in Generator or Planner: cut 2026-12-14 (team decision 1)
- **[R2] [R3]** Recognition of cooked or finished dishes, including the prototype's "Dish photo -> Grocery list" mode; generated images of recipes or dishes, including the prototype's dish pixel-art prompt; estimating ingredient quantities from photos
- Non-English receipts or UI
- **[R3]** More than 3 receipt images per request; more than 3 dishes per plan
- Servings or number-of-people inputs
- Nutrition database integration or precise nutrition analysis
- Personalized daily calorie targets or long-term diet plans
- Grocery ordering, price comparison, cost calculation, or guaranteed savings
- Automatic pantry stock or remaining-quantity tracking
- Medical dietary advice or allergen-free guarantees
- User accounts, databases, cloud deployment

---

## 6. Constraints and Milestones

- **Final deadline**: December 16, 2026, **[R3]** 11:59 PM ET. Generator and Planner are both Must-have (Q13); Generator is built first.
- **This milestone**: complete Inception and approve units of work, then stop before Construction (Q22). **[R3]** Construction runs 2026-12-14 to 12-16 on the schedule in `unit-of-work.md` Section 7.
- **[R3] Photo cut**: applied 2026-12-14 under the rule below. The team tells the TA; `vision.md` and `README.md` are updated by AI (R3-Q7).
- **[R3] Could items** (FR-6.7, FR-9.11, FR-10.5, NFR-5.11) are built in their scheduled slots only. See A-11 for how they relate to "no further feature cuts" (R3-Q5).
- **[R3] Prototype**: code in `src/receiptchef/` from commit `07ef6ac` and snapshot `e797206` is reference only. Code Generation may adapt its image preparation, Pydantic schemas, Streamlit UI and ingredient art; prototype files are deleted when their replacements are generated (R3-Q9).
- ~~**[R2] Photo priority (CR-CQ4: A)**: photo requirements (FR-2.11 to FR-2.17, FR-3.9, NFR-5.9, NFR-5.10, and the photo parts of FR-2.1, FR-2.6 to FR-2.8, FR-2.10, FR-3.2, FR-3.8) are **Should**. They are built in U2 right after the receipt flow works and are the first work cut if time runs short. If they are cut, the team tells the TA and updates `vision.md` and `README.md`.~~ (applied in Revision 3)
- **[R2] Revision**: this revision (2026-12-05) changes documents only; Construction has not started.
- **Extensions**: Security Baseline disabled; Resiliency Baseline disabled; Property-Based Testing Partial.

---

## 7. Assumptions (Please Confirm or Change During Review)

| ID | Assumption | Reason |
|---|---|---|
| A-1 | Chat messages and Planner descriptions are limited to 500 characters; dietary free text to 200. | CQ1 added an open chat box; a length limit is needed for prompt-injection and cost control. |
| A-2 | Duplicate items are flagged for review (not merged automatically). | vision.md 2.2: "Review repeated or unclear entries". |
| A-3 | Unresolved unclear items block confirmation until the user confirms, edits, or removes them. | vision.md 2.2: unclear items must not be silently treated as correct. |
| A-4 | **[R3]** If one of several receipt images is unreadable, items from the readable images are still shown and only the failed image needs re-upload. | Keeps user progress with multi-image upload. |
| A-5 | Skipping onboarding is remembered (in the preferences file) so it is not shown on every launch. | Avoids repeated prompts; user can still open settings. |
| A-6 | Suggested store-purchase units are model estimates and labeled as approximate. | No price or product database (out of scope). |
| A-7 | **[R3]** With up to 3 long receipts, extraction may return more than 60 rows. All rows are shown, and confirmation is blocked with a message until the list has 60 items or fewer. | Keeps the 60-item limit (FR-3.6) without silently dropping items. |
| A-8 | **[R3] CUT** ~~Photo items use only the statuses `food` and `unclear`; non-food objects in a photo are left out by the model rather than returned as `non_food`.~~ | ~~Unlike receipt lines, photos have no tax or bag lines that need to be shown as excluded.~~ |
| A-9 | **[R3] CUT** ~~Receipts are extracted before photos, in upload order, so items appear grouped by source.~~ | ~~Predictable order for the progress indicator and the table.~~ |
| A-10 | **[R3]** Sample mode runs the Python dietary check on the recorded plan against the user's saved preferences and withholds a sample plan that conflicts, rather than showing an unsafe plan or generating a new one. | FR-1.8 (never relax a restriction) must hold even without the model. |
| A-11 | **[R3]** R3-Q5 ("no further feature cuts") protects the Must features of U1, U3, U4 and U5. The new **Could** items (FR-6.7, FR-9.11, FR-10.5) are built only in their scheduled slots; if a slot is not reached, the item is left out without a further change request. | Could priority means optional; the team chose to reduce test depth rather than drop Must features. |

---

## 8. Traceability to Vision

| vision.md section | Requirements |
|---|---|
| 2.1 Onboarding and Dietary Preferences | FR-1 |
| 2.2 Generator: Receipts **[R3]** | FR-2, FR-3 (photo items FR-2.11 to FR-2.17, FR-3.9 cut) |
| 2.3 Recipe Preferences | FR-4 |
| 2.4 Recipe Results | FR-5, FR-6 |
| 2.5 Plan B | FR-7 |
| 2.6 Follow-Up | FR-8 |
| 2.7 Planner | FR-9 |
| 3 Out of Scope | Section 5 |
| 4 Open Questions | Q7 -> NFR-5.5; Q8 -> FR-3.2; Q9 / CQ4 -> FR-3.4, FR-3.5; Q10 -> FR-1.4, FR-1.6; Q11 / CR-Q9 -> FR-2.10 (receipt images and ingredient photos); ~~**[R2]** photo test priorities (CR-Q10 / CR-CQ1) -> NFR-5.9; confirmations per photo (CR-Q6, CR-Q11) -> FR-2.16, NFR-5.10~~ (cut, R3) |
| README.md "Planned LLM Integration" and "Project Scope" **[R3]** | FR-2.1, FR-3.8, NFR-5.8, Section 5 |
| **[R3]** Prototype (`07ef6ac`, `e797206`) features adopted | Ingredient art -> FR-6.7, FR-9.11; sample mode -> FR-10.5, NFR-5.11; image preparation -> FR-2.2 (already required) |

---

## 9. [R2] Change Summary (Revision 2, 2026-12-05)

| Area | Change |
|---|---|
| Key decisions | Added Section 1.3 (CR-Q1 to CR-Q19, CR-CQ1 to CR-CQ4) |
| Users | Added photo use cases |
| FR-2 | Retitled; FR-2.1, 2.6, 2.7, 2.8, 2.10 broadened to photos; new FR-2.11 to FR-2.17 (Should) |
| FR-3 | FR-3.2, 3.4 updated; new FR-3.8 (source column) and FR-3.9 (resolve with alternatives, Should) |
| FR-10 | FR-10.3 progress names the image being read |
| NFR | NFR-1.6 (no separate image-recognition services), NFR-2.3, 2.4, 2.6, NFR-3.2 (up to 6 extraction calls), NFR-5.4, 5.8, new NFR-5.9 and 5.10, NFR-6.3 candidates |
| Out of scope | Food-photo recognition removed; cooked dishes, generated images, quantities from photos, more than 3 + 3 images, photos in Planner added |
| Constraints | Photo priority Should and cut rule |
| Assumptions | A-4 broadened; new A-7 (more than 60 rows), A-8 (photo statuses), A-9 (extraction order) |
| Unchanged | FR-1, FR-4 to FR-9 (recipes use the confirmed list regardless of its source), NFR-4, NFR-6.1 / 6.2, NFR-7, extension configuration |

---

## 10. [R3] Change Summary (Revision 3, 2026-12-14)

| Area | Change |
|---|---|
| Key decisions | Added Section 1.4 (team decisions 1-2, R3-Q1 to R3-Q13); photo decisions in Section 1.3 marked superseded |
| Users | Photo use cases cut; users without a receipt add items by hand |
| FR-2 | Retitled "Receipt Upload and Extraction"; FR-2.1, 2.2, 2.6, 2.7, 2.8, 2.10 narrowed to receipts; FR-2.11 to FR-2.17 cut |
| FR-3 | FR-3.2, 3.4, 3.8 narrowed to receipts; FR-3.9 cut |
| FR-6 / FR-9 | New FR-6.7 and FR-9.11 (Could): bundled ingredient icons on dish ingredient lists and the shopping list |
| FR-10 | FR-10.3 names the receipt being read; new FR-10.5 (Could): sample mode with recorded responses and no API calls |
| NFR | NFR-1.6 (static icons allowed, no image generation), NFR-2.3, 2.4, 2.6, NFR-3.2 (at most 3 extraction calls), NFR-5.1 (coverage may be lowered if the schedule slips), NFR-5.4, NFR-5.5 (at least 3 receipts by 2026-12-15 noon), NFR-5.8; NFR-5.9 and 5.10 cut; new NFR-5.11 (Could); NFR-6.3 photo candidates cut, icon-matching candidate added (advisory) |
| Out of scope | Ingredient photos; prototype dish-photo mode and dish pixel-art prompt |
| Constraints | Deadline 11:59 PM ET; Construction 2026-12-14 to 12-16; Could items rule; prototype reference rule |
| Assumptions | A-4, A-7 narrowed; A-8, A-9 cut; new A-10 (sample mode respects dietary preferences), A-11 (Could items and R3-Q5) |
| Unchanged | FR-1, FR-4, FR-5, FR-7, FR-8, FR-9.1 to 9.10, NFR-4, NFR-6.1 / 6.2, NFR-7, extension configuration |

## 11. [S4] Change Summary (Step 4 Back-Propagation, 2026-12-16)

Source: `construction/step4-propagation-register.md` rows R-1 to R-6, approved by the team at Checkpoint 1 (2026-12-16).

| Row | Requirement | Change | Design source |
|---|---|---|---|
| R-1 | NFR-1.4 | Client path `infra/llm_client.py`; sample client as a second protocol implementation; Ollama backup not built | D-6, C-28 |
| R-2 | FR-5.7 | Three end states after 3 calls: Plan B, no plan shown, or "Try again" | U3-D7, U3-D8, U3-D21, BR-B6 |
| R-3 | FR-10.6 (new) | Data-file error message; unreviewed dietary term list never used | U3-D4, U3-D22 |
| R-4 | FR-3.2 | "Highlighted" = "Needs review" status plus warning line; resolved by OK, "Looks right", rename, or remove | U2-D10, U2-D11, U2-D16 |
| R-5 | FR-10.5 | Turning sample mode on also clears the session; the setting is not saved | S-D4, S-D5 |
| R-6 | Header | Revision 3 marked approved; Step 4 note added | `aidlc-state.md` |
| Unchanged | All other requirements | Checked against U1 to U5 and sample-mode decisions; see the register's "no change" table | - |
