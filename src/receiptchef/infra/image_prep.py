"""Receipt image preparation (C-23): validate, strip metadata, resize, re-encode.

Adapted from the prototype `prepare_image` (D-15). Design: U2 business-rules.md BR-I2 to BR-I4,
nfr-design-patterns.md PU2-1. Images stay in memory (NFR-2.2).
"""

from __future__ import annotations

import io
import warnings

from PIL import Image, ImageOps, UnidentifiedImageError

from receiptchef.domain.models import MAX_IMAGE_BYTES, PreparedImage
from receiptchef.domain.results import PrepareResult

MAX_LONG_EDGE = 1568  # FR-2.2
MAX_PIXELS = 40_000_000
JPEG_QUALITY = 88
ACCEPTED_FORMATS = frozenset({"JPEG", "PNG", "WEBP"})


def prepare_image(data: bytes) -> PrepareResult:
    """Return a metadata-free JPEG of at most 1568 px, or a rejection reason. Never raises."""
    if len(data) > MAX_IMAGE_BYTES:
        return PrepareResult(status="rejected", reason="too_large")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as source:
                if source.format not in ACCEPTED_FORMATS:
                    return PrepareResult(status="rejected", reason="unsupported_type")
                if source.width * source.height > MAX_PIXELS:
                    return PrepareResult(status="rejected", reason="unreadable")
                oriented = ImageOps.exif_transpose(source)
                # A fresh RGB copy carries no EXIF, ICC or text chunks (BR-I3).
                clean = Image.new("RGB", oriented.size, "white")
                rgba = oriented.convert("RGBA")
                clean.paste(rgba, mask=rgba.getchannel("A"))
        clean.thumbnail((MAX_LONG_EDGE, MAX_LONG_EDGE))
        output = io.BytesIO()
        clean.save(output, format="JPEG", quality=JPEG_QUALITY)
    except UnidentifiedImageError:
        return PrepareResult(status="rejected", reason="unsupported_type")
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError,
            Image.DecompressionBombWarning, MemoryError):  # fmt: skip
        return PrepareResult(status="rejected", reason="unreadable")
    jpeg = output.getvalue()
    if len(jpeg) > MAX_IMAGE_BYTES:  # pragma: no cover - a 1568 px JPEG is far below 10 MB
        return PrepareResult(status="rejected", reason="too_large")
    return PrepareResult(status="ok", image=PreparedImage(data=jpeg, media_type="image/jpeg"))
