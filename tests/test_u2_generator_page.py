"""Generator page with AppTest and FakeLLMClient (integration checkpoint 2, U1-D15).

Journey A steps 2-5 and Journey B steps 2-3 (receipt version); US-UPL-01 to 03, US-REV-01 to 03.
"""

from __future__ import annotations

import io
from typing import Any

from PIL import Image
from streamlit.testing.v1 import AppTest

from receiptchef.domain.results import LLMResponse
from receiptchef.services.prompts import ReceiptExtractionSchema, ReceiptLineSchema
from tests.fakes.fake_llm_client import FakeLLMClient


def _page(fake: object) -> None:
    from receiptchef.services.registry import make_services
    from receiptchef.ui.pages import generator
    from receiptchef.ui.session import SessionStore
    from tests.u3_data import REFERENCE, TERMS

    generator.render(SessionStore(), make_services(fake, REFERENCE, TERMS))


def png(color: str = "white") -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (60, 120), color).save(buf, format="PNG")
    return buf.getvalue()


def upload(n: int) -> list[tuple[str, bytes, str]]:
    colors = ["white", "gray", "black", "red"]
    return [(f"receipt{i + 1}.png", png(colors[i]), "image/png") for i in range(n)]


def line(raw: str, name: str, status: str = "food", **kw: Any) -> ReceiptLineSchema:
    return ReceiptLineSchema(raw_text=raw, ingredient_name=name, status=status, **kw)


def receipt(*lines: ReceiptLineSchema) -> ReceiptExtractionSchema:
    return ReceiptExtractionSchema(image_kind="receipt", items=list(lines))


def start(fake: FakeLLMClient, files: list[tuple[str, bytes, str]]) -> AppTest:
    at = AppTest.from_function(_page, args=(fake,), default_timeout=30)
    at.run()
    assert not at.exception, at.exception
    at.file_uploader[0].set_value(files).run()
    assert not at.exception, at.exception
    return at


def click(at: AppTest, key: str) -> AppTest:
    at.button(key=key).click().run()
    assert not at.exception, at.exception
    return at


def texts(at: AppTest) -> str:
    parts: list[object] = []
    for group in (at.markdown, at.warning, at.info, at.error, at.success, at.caption):
        parts += [e.value for e in group]
    return "\n".join(str(p) for p in parts)


def rows(at: AppTest) -> list[Any]:
    return list(at.session_state["rc_rows"])


def test_journey_a_upload_review_confirm() -> None:
    """Journey A steps 2-5."""
    fake = FakeLLMClient(
        [
            receipt(
                line("LG EGGS", "eggs"),
                line(
                    "GRN ONION BCH",
                    "green onions",
                    "unclear",
                    explanation="a bunch of green onions / scallions",
                ),
                line("BAG FEE", "bag", "non_food"),
            ),
            receipt(line("TOFU FIRM", "firm tofu"), line("EGGS DOZ", "Eggs", quantity=12)),
            receipt(line("CREAM HVY", "heavy cream")),
        ]
    )
    at = start(fake, upload(3))
    click(at, "extract_button")
    assert fake.calls == ["vision:ReceiptExtractionSchema"] * 3
    assert [r.name for r in rows(at)] == [
        "eggs",
        "green onions",
        "firm tofu",
        "Eggs",
        "heavy cream",
    ]
    shown = texts(at)
    assert "GRN ONION BCH - **green onions** - a bunch of green onions / scallions" in shown
    assert "3 items need review." in shown  # 1 unclear row + 2 duplicate rows (BR-K1)
    assert at.button(key="confirm_list_button").disabled

    click(at, "looks_right_r1-2")  # step 3
    click(at, "dup_merge_d1")  # step 4: merge eggs
    assert [r.name for r in rows(at)] == ["eggs", "green onions", "firm tofu", "heavy cream"]
    assert rows(at)[0].on_receipt == "12"
    for staple in ("rice", "soy sauce"):
        at.text_input[0].set_value(staple)
        click(at, "add_ingredient_button")
    assert [r.source for r in rows(at)][-2:] == ["user", "user"]

    assert not at.button(key="confirm_list_button").disabled
    click(at, "confirm_list_button")  # step 5
    confirmed = at.session_state["rc_confirmed_list"]
    assert confirmed.items == [
        "eggs",
        "green onions",
        "firm tofu",
        "heavy cream",
        "rice",
        "soy sauce",
    ]
    assert "Ingredient list confirmed (6 items)." in texts(at)
    click(at, "edit_list_button")
    assert at.session_state["rc_confirmed_list"] is None


def test_journey_b_peanuts_kept_and_confirmed() -> None:
    """Journey B steps 2-3: the allergy check is U3's job; U2 keeps the row."""
    fake = FakeLLMClient(
        [receipt(line("PEANUTS RSTD", "peanuts"), line("HALAL CHKN THGH", "chicken thighs"))]
    )
    at = start(fake, upload(1))
    click(at, "extract_button")
    click(at, "confirm_list_button")
    assert at.session_state["rc_confirmed_list"].items == ["peanuts", "chicken thighs"]


def test_four_files_use_first_three() -> None:
    """US-UPL-01 Scenario 2."""
    fake = FakeLLMClient([receipt(line("A", "apples"))] * 3)
    at = start(fake, upload(4))
    assert "at most three receipts" in texts(at)
    click(at, "extract_button")
    assert len(fake.calls) == 3


def test_rejected_file_is_named_and_others_stay() -> None:
    """US-UPL-01 Scenario 3."""
    fake = FakeLLMClient([receipt(line("A", "apples"))])
    at = start(fake, [("notes.jpg", b"not an image", "image/jpeg"), *upload(1)])
    assert "`notes.jpg` is not a JPEG, PNG or WebP image." in texts(at)
    assert not at.button(key="extract_button").disabled
    click(at, "extract_button")
    assert len(fake.images) == 1


def test_not_a_receipt_then_replacement_keeps_edits() -> None:
    """US-UPL-03 Scenarios 2 and 3."""
    fake = FakeLLMClient(
        [
            receipt(line("MILK", "milk")),
            ReceiptExtractionSchema(image_kind="other", items=[]),
            receipt(line("RICE", "rice")),
        ]
    )
    at = start(fake, upload(2))
    click(at, "extract_button")
    assert "Receipt 2 (`receipt2.png`) doesn't look like a grocery receipt." in texts(at)
    at.text_input[0].set_value("olive oil")
    click(at, "add_ingredient_button")
    at.file_uploader[1].set_value(("better.png", png("blue"), "image/png")).run()
    assert not at.exception, at.exception
    assert [r.name for r in rows(at)] == ["milk", "olive oil", "rice"]
    assert rows(at)[2].source_index == 1
    assert at.session_state["rc_image_names"] == ["receipt1.png", "better.png"]
    assert "doesn't look like a grocery receipt" not in texts(at)


def test_unavailable_then_try_again() -> None:
    """US-ERR-01 / FR-10.2: only the failed receipt is read again."""
    fake = FakeLLMClient(
        [LLMResponse[ReceiptExtractionSchema].unavailable("timeout"), receipt(line("RICE", "rice"))]
    )
    at = start(fake, upload(1))
    click(at, "extract_button")
    assert "We couldn't reach the AI service" in texts(at)
    click(at, "retry_receipt_1")
    assert [r.name for r in rows(at)] == ["rice"] and len(fake.calls) == 2


def test_no_food_found_blocks_confirm() -> None:
    """US-REV-03 Scenario 4, US-UPL-02 Scenario 2."""
    fake = FakeLLMClient([receipt(line("BAG FEE", "bag", "non_food"))])
    at = start(fake, upload(1))
    click(at, "extract_button")
    shown = texts(at)
    assert "We didn't find any food" in shown and "Add at least one ingredient." in shown
    assert at.button(key="confirm_list_button").disabled


def test_more_than_60_rows_shown_but_blocked() -> None:
    """US-REV-02 Scenario 6 (A-7)."""
    many = receipt(*[line(f"ITEM {i}", f"food number {i}x") for i in range(61)])
    at = start(FakeLLMClient([many]), upload(1))
    click(at, "extract_button")
    assert len(rows(at)) == 61
    assert "Remove items until the list has 60 or fewer (now 61)." in texts(at)
    assert at.button(key="confirm_list_button").disabled


def test_extract_again_needs_second_click_and_start_over_clears() -> None:
    """BR-K6, BR-K5."""
    fake = FakeLLMClient([receipt(line("A", "apples")), receipt(line("B", "bread"))])
    at = start(fake, upload(1))
    click(at, "extract_button")
    at.file_uploader[0].set_value(upload(2)[1:]).run()
    click(at, "extract_button")
    assert "replaces your list" in texts(at) and len(fake.calls) == 1
    click(at, "extract_button")
    assert [r.name for r in rows(at)] == ["bread"]
    click(at, "start_over_button")
    assert at.session_state["rc_rows"] == [] and at.session_state["rc_extraction"] is None
