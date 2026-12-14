# ReceiptChef

ReceiptChef helps international students answer two everyday cooking questions: **What do I need to make this dish?** and **What can I cook with the groceries I bought?** Upload a dish photo or grocery receipt, review the ingredients, and get a recipe with an illustrated shopping list.

![ReceiptChef’s local Streamlit interface with a pixel-art fried rice bowl, two workflow tabs, and a dish photo upload area](src/receiptchef/assets/interface-preview.png)

## Try the demo

From the repository root, use **uv** with **Python 3.12 or later** to launch the local Streamlit app.

```sh
uv run streamlit run src/receiptchef/app.py
```

Open the local URL printed in your terminal. In **Dish photo → Grocery list**, select **Try the egg fried rice sample**, then **Make grocery list**. The walkthrough uses a saved recipe and receipt, so you can explore it without an API key. In **Grocery receipt → Recipe**, select **Try the Wegmans receipt sample** to review a saved 13-item receipt, then **Confirm groceries and suggest a dish** for a beef and bok choy stir-fry. If live mode is enabled, turn on **Use the saved samples** first.

![Egg fried rice grocery list showing rice, eggs, and green onions under Already have, with cooking oil and soy sauce under To buy](src/receiptchef/assets/grocery-list-preview.png)

Uncheck **Rice** in the ingredient checklist to move it from **Already have** to **To buy**. The quantities tell you how much the recipe calls for. You decide whether you have enough.

## How it works

| Starting point | What you review | What you get |
| --- | --- | --- |
| **Dish photo** | Confirm or correct the suggested dish name. Review which ingredients appear in the photo and which the recipe assumes. | One recipe and an editable shopping list. Groceries confirmed from a receipt can prefill **Already have**. |
| **Grocery receipt** | Check the suggested names for abbreviated food entries, remove anything you’ve used up, and add pantry staples. | One dish based on your confirmed groceries, with cooking time, quantities, numbered instructions, and missing ingredients. |

Each workflow accepts one JPEG, PNG, or WebP image up to 10 MB. In live mode, Claude interprets the image and proposes a recipe. Pydantic validates its structured response, and the app builds the two grocery lists from the recipe and your selections.

### Use your own photos

Create a local `.env` file in the repository root, or update your existing one. Enter your Anthropic API key and a vision-capable model ID available to your account.

```dotenv
ANTHROPIC_API_KEY=your_api_key_here
RECEIPTCHEF_MODEL=your_vision_model_id
```

Restart Streamlit after changing these settings. Uploading an image gives you a local preview. Selecting **Identify dish** or **Read food items** sends the prepared image to Anthropic for analysis. The app keeps uploaded images in session memory, and Git ignores the local `.env` file.

### Run the interface tests

```sh
uv run python -m unittest discover -s tests -v
```

The tests exercise grocery-list edits and a simulated service failure to check that retrying preserves the corrected dish name.

## Project notes

ReceiptChef is an **INFO 5940 team project** built with Python, Streamlit, Pillow, Pydantic, and the Anthropic SDK. The current prototype handles one dish at a time. The broader project design includes fridge and pantry photos, dietary preferences, multi-dish planning, and follow-up questions.

| Resource | What you’ll find |
| --- | --- |
| [Product vision](vision.md) | The student cooking problem, intended features, and project scope |
| [Technical environment](technical-environment.md) | Architecture, model integration, and testing plans |
| [Ingredient catalog](src/receiptchef/assets/ingredient-catalog.json) | Pixel-art filenames, ingredient labels, and recognized aliases |
| [AI-DLC audit](aidlc-docs/audit.md) | Team decisions and approvals from the design process |

## Team

| Contributor | NetID | Project responsibility |
| --- | --- | --- |
| ShuYi Wang | sw2536 | AI-DLC workflow and process records |
| Zhiqu Ran | zr226 | Technical environment document |
| Jiahui Chen | jc3954 | README and product vision |
| Hefeng Zhang | hz822 | README and product vision |
| Yueming Wu | yrw2 | AI-DLC workflow and process records |
