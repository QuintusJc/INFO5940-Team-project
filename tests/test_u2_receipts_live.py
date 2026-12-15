"""Live receipt test (NFR-5.6): calls the real API; run manually with `uv run pytest -m live -s`.

Reports, per fixture and overall, the percentage of expected ingredients found. No threshold.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from dotenv import dotenv_values

from receiptchef.infra.image_prep import prepare_image
from receiptchef.infra.llm_client import AnthropicLLMClient
from receiptchef.services.extraction_service import ReceiptExtractionService
from tests.receipt_scoring import FIXTURES, expected_files, load_expected, score

PROJECT_ENV = Path(__file__).resolve().parents[1] / ".env"


@pytest.mark.live
def test_live_receipt_extraction_report() -> None:
    env = dotenv_values(PROJECT_ENV)
    key = env.get("ANTHROPIC_API_KEY")
    if not key or key == "your_api_key_here":
        pytest.skip("ANTHROPIC_API_KEY is not set in .env")
    model = env.get("RECEIPTCHEF_MODEL") or "claude-sonnet-5-5"
    service = ReceiptExtractionService(AnthropicLLMClient(api_key=key, model=model))

    for image in sorted(FIXTURES.glob("*.png")) + sorted(FIXTURES.glob("*.jp*g")):
        if not (FIXTURES / f"{image.stem}.expected.json").exists():
            print(f"SKIP {image.name}: no expected-ingredients file")

    found = total = 0
    print(f"\nLive receipt report (model {model})")
    for path in expected_files():
        expected = load_expected(path)
        prepared = prepare_image((FIXTURES / expected.image).read_bytes())
        assert prepared.status == "ok" and prepared.image is not None, expected.image
        result = service.extract([prepared.image])
        status = result.per_image[0].status
        s = score(expected, result.rows)
        found += s.found
        total += s.total
        label = "reviewed" if expected.reviewed_by else "draft"
        print(
            f"{expected.image} [{expected.store}, {label}] status={status} "
            f"found {s.found}/{s.total} ({s.found_percent}%) leaks={s.leaks} "
            f"unexpected_rows={s.unexpected_names} missing={s.missing}"
        )
        assert status in {"ok", "unreadable", "not_a_receipt", "invalid_output", "unavailable"}
    if total:
        print(f"OVERALL found {found}/{total} ({round(100 * found / total)}%)")
