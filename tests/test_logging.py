"""Logging allow-list (BR-E4, BR-E5, NR-7)."""

from __future__ import annotations

import logging

import pytest

from receiptchef.infra.logging_setup import LOGGER_NAME, LogFieldError, configure_logging, log_event


@pytest.fixture
def records(caplog: pytest.LogCaptureFixture) -> pytest.LogCaptureFixture:
    configure_logging()
    logging.getLogger(LOGGER_NAME).propagate = True  # let caplog see the records
    caplog.set_level(logging.INFO, logger=LOGGER_NAME)
    return caplog


def test_event_line_has_only_given_fields(records: pytest.LogCaptureFixture) -> None:
    log_event("extraction", "vision_json", 1200, error_kind="timeout", item_count=3)
    assert records.messages == [
        "event stage=extraction step=vision_json duration_ms=1200 error_kind=timeout item_count=3"
    ]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"stage": "Receipt: 2 LB PEANUTS", "step": "x", "duration_ms": 1},
        {"stage": "ok", "step": "sk-ant-secret", "duration_ms": 1},
        {"stage": "ok", "step": "x", "duration_ms": -1},
        {"stage": "ok", "step": "x", "duration_ms": 1, "error_kind": "boom: prompt text"},
        {"stage": "ok", "step": "x", "duration_ms": 1, "item_count": True},
    ],
)
def test_invalid_fields_rejected(
    records: pytest.LogCaptureFixture, kwargs: dict[str, object]
) -> None:
    with pytest.raises(LogFieldError):
        log_event(**kwargs, strict=True)  # type: ignore[arg-type]
    log_event(**kwargs)  # type: ignore[arg-type]
    assert records.messages == ["event stage=logging step=log_rejected"]


def test_configure_logging_is_idempotent() -> None:
    configure_logging()
    configure_logging()
    handlers = [
        h for h in logging.getLogger(LOGGER_NAME).handlers if getattr(h, "_receiptchef", False)
    ]
    assert len(handlers) == 1


def test_library_loggers_are_capped(monkeypatch: pytest.MonkeyPatch) -> None:
    """U1-D23: SDK debug logs contain request bodies, so they stay off."""
    monkeypatch.setenv("RECEIPTCHEF_LOG_LEVEL", "DEBUG")
    logging.getLogger("anthropic").setLevel(logging.DEBUG)
    configure_logging()
    for name in ("anthropic", "httpx", "httpcore"):
        assert logging.getLogger(name).getEffectiveLevel() >= logging.WARNING
