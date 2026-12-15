"""Safe logging (C-26): allow-listed fields only, standard error only (BR-E4, BR-E5, NFR-2.6)."""

from __future__ import annotations

import logging
import os
import re
import sys
from typing import get_args

from receiptchef.domain.models import ErrorKind

LOGGER_NAME = "receiptchef"
QUIET_LIBRARIES = ("anthropic", "httpx", "httpcore")
_IDENTIFIER = re.compile(r"[a-z_]{1,40}")
_ERROR_KINDS: frozenset[str] = frozenset(get_args(ErrorKind))
_logger = logging.getLogger(LOGGER_NAME)


class LogFieldError(ValueError):
    """A log field was not allowed (raised in strict mode, used by tests)."""


def configure_logging() -> None:
    """Attach one standard-error handler to the project logger (idempotent)."""
    level = os.environ.get("RECEIPTCHEF_LOG_LEVEL", "INFO").upper()
    _logger.setLevel(level if level in logging.getLevelNamesMapping() else "INFO")
    _logger.propagate = False
    # The SDK logs whole request bodies (prompts, receipt text) at DEBUG: never allow that (U1-D23).
    for library in QUIET_LIBRARIES:
        logging.getLogger(library).setLevel(logging.WARNING)
    if not any(getattr(h, "_receiptchef", False) for h in _logger.handlers):
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        handler._receiptchef = True  # type: ignore[attr-defined]
        _logger.addHandler(handler)


def _check(
    stage: str,
    step: str,
    duration_ms: int,
    revisions: int | None,
    error_kind: str | None,
    item_count: int | None,
    unclear_count: int | None,
) -> None:
    for name, value in (("stage", stage), ("step", step)):
        if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
            raise LogFieldError(f"{name} must match [a-z_]{{1,40}}")
    for name, number in (
        ("duration_ms", duration_ms),
        ("revisions", revisions),
        ("item_count", item_count),
        ("unclear_count", unclear_count),
    ):
        if number is not None and (type(number) is not int or number < 0):
            raise LogFieldError(f"{name} must be a non-negative integer")
    if error_kind is not None and error_kind not in _ERROR_KINDS:
        raise LogFieldError("error_kind must be an ErrorKind")


def log_event(
    stage: str,
    step: str,
    duration_ms: int,
    revisions: int | None = None,
    error_kind: ErrorKind | None = None,
    item_count: int | None = None,
    unclear_count: int | None = None,
    *,
    strict: bool = False,
) -> None:
    """Log one event. Invalid fields are dropped (a `log_rejected` line) or raise when strict."""
    try:
        _check(stage, step, duration_ms, revisions, error_kind, item_count, unclear_count)
    except LogFieldError:
        if strict:
            raise
        _logger.warning("event stage=logging step=log_rejected")
        return
    parts = [f"event stage={stage} step={step} duration_ms={duration_ms}"]
    for name, value in (
        ("revisions", revisions),
        ("error_kind", error_kind),
        ("item_count", item_count),
        ("unclear_count", unclear_count),
    ):
        if value is not None:
            parts.append(f"{name}={value}")
    _logger.info(" ".join(parts))
