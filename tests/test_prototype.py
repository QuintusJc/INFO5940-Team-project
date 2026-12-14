import io
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from anthropic import APIConnectionError
from PIL import Image
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "src/receiptchef/app.py"
sys.path.insert(0, str(APP.parent))
from kitchen import SAMPLE_GUESS, SAMPLE_RECIPE, closest_name


class PrototypeTest(unittest.TestCase):
    def test_sample_grocery_edits(self):
        with patch.dict(os.environ, ANTHROPIC_API_KEY="your_api_key_here"):
            app = AppTest.from_file(APP, default_timeout=45).run()
            self.assertEqual(len(app.file_uploader), 2)
            png = io.BytesIO()
            Image.new("RGB", (10, 8)).save(png, "PNG")
            app.file_uploader[0].set_value(("dish.png", png.getvalue(), "image/png")).run()
            self.assertTrue(any("Preview only" in c.value for c in app.caption))
            app.tabs[0].button[0].click().run()
            app.tabs[0].button[0].click().run()
            checklist = app.data_editor[0]
            owned, buy = [el.proto.body for el in app.tabs[0].get("html")]
            self.assertIn("<strong>Rice</strong>", owned)
            self.assertIn("<strong>Soy sauce</strong>", buy)
            self.assertIn("<img", owned)
            app.session_state[checklist.key] = {
                "edited_rows": {0: {"Owned": False}}, "added_rows": [], "deleted_rows": []}
            app.run()
            owned, buy = [el.proto.body for el in app.tabs[0].get("html")]
            self.assertNotIn("<strong>Rice</strong>", owned)
            self.assertIn("<strong>Rice</strong>", buy)

            app.tabs[1].button[0].click().run()
            editor = app.tabs[1].data_editor[0]
            self.assertEqual(editor.value.iloc[8]["entry"], "WB BAG PET SHAI BO")
            app.session_state[editor.key] = {
                "edited_rows": {}, "added_rows": [], "deleted_rows": [8]}
            app.tabs[1].button[0].click().run()
            owned, buy = [el.proto.body for el in app.tabs[1].get("html")]
            self.assertIn("<strong>Bok choy</strong><small>4 small heads, halved</small>", buy)
            self.assertIn("<strong>Shaved beef</strong>", owned)
            self.assertIn("<strong>Bananas</strong><small>Not needed for this dish</small>", owned)
            app.tabs[0].button[0].click().run()
            owned, buy = [el.proto.body for el in app.tabs[0].get("html")]
            self.assertIn("<strong>Eggs</strong>", owned)
            self.assertIn("<strong>Rice</strong>", buy)
            self.assertFalse(app.exception)

    def test_photo_retry_keeps_corrected_name(self):
        png = io.BytesIO()
        Image.new("RGB", (10, 8)).save(png, "PNG")
        error = APIConnectionError(request=httpx.Request("POST", "https://example.test"))
        with patch.dict(os.environ, ANTHROPIC_API_KEY="test"), patch(
            "kitchen.ask", side_effect=[SAMPLE_GUESS, error, SAMPLE_RECIPE]
        ) as model:
            app = AppTest.from_file(APP, default_timeout=45).run()
            app.file_uploader[0].set_value(("dish.png", png.getvalue(), "image/png")).run()
            app.tabs[0].button[0].click().run()
            app.text_input[0].set_value("Scallion egg fried rice").run()
            app.tabs[0].button[-1].click().run()
            self.assertTrue(app.error)
            self.assertEqual(app.text_input[0].value, "Scallion egg fried rice")
            app.tabs[0].button[-1].click().run()
            self.assertFalse(app.error)
            self.assertFalse(app.exception)
            self.assertEqual(model.call_args.args[2]["dish"], "Scallion egg fried rice")
            self.assertTrue(app.tabs[0].data_editor)

    def test_icon_names_match_longer_receipt_names(self):
        names = ["eggs", "shaved beef", "coca-cola", "sweet potatoes", "bok choy", "onion", "white onion",
                 "green onions", "garlic cloves", "pecans", "skyr", "cooking oil", "soy sauce"]
        for long_name, expected in [
            ("Shaved beef steak", "shaved beef"), ("Coca-Cola Classic soda", "coca-cola"),
            ("Microwavable sweet potatoes", "sweet potatoes"), ("Bagged petite Shanghai bok choy", "bok choy"),
            ("White onion", "white onion"), ("Peeled garlic cloves", "garlic cloves"),
            ("Green onions (scallions), bunch", "green onions"), ("Caramelized pecans", "pecans"),
            ("Wegmans organic large brown eggs", "eggs"), ("Icelandic-style yogurt (skyr)", "skyr"),
            ("Neutral cooking oil", "cooking oil"), ("Black pepper", None), ("Eggplant", None),
        ]:
            self.assertEqual(closest_name(long_name, names), expected, long_name)


if __name__ == "__main__":
    unittest.main()
