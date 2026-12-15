"""C-23 image preparation (US-UPL-01 Scenarios 3-4, US-TRU-02 Scenario 1; TP-U2-8)."""

from __future__ import annotations

import io

import pytest
from hypothesis import given
from hypothesis import strategies as st
from PIL import Image

from receiptchef.domain.models import MAX_IMAGE_BYTES
from receiptchef.infra.image_prep import MAX_LONG_EDGE, prepare_image

GPS_IFD = 0x8825
ORIENTATION = 0x0112


def encode(img: Image.Image, fmt: str, **kw: object) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format=fmt, **kw)
    return buf.getvalue()


def gps_jpeg(size: tuple[int, int] = (40, 20), orientation: int = 1) -> bytes:
    img = Image.new("RGB", size, "red")
    exif = Image.Exif()
    exif[ORIENTATION] = orientation
    exif[0x010F] = "PhoneMaker"
    exif.get_ifd(GPS_IFD)[2] = (42.0, 26.0, 50.0)  # GPSLatitude
    return encode(img, "JPEG", exif=exif.tobytes())


def opened(data: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(data))
    img.load()
    return img


def assert_clean_jpeg(data: bytes) -> Image.Image:
    img = opened(data)
    assert img.format == "JPEG"
    assert max(img.size) <= MAX_LONG_EDGE
    assert len(img.getexif()) == 0 and "exif" not in img.info and "icc_profile" not in img.info
    return img


@st.composite
def image_bytes(draw: st.DrawFn) -> bytes:
    """Small valid images in each accepted format (with and without EXIF), plus random bytes."""
    kind = draw(st.sampled_from(["jpeg_exif", "png", "webp", "random"]))
    if kind == "random":
        return draw(st.binary(max_size=2048))
    size = (draw(st.integers(1, 64)), draw(st.integers(1, 64)))
    if kind == "jpeg_exif":
        return gps_jpeg(size, orientation=draw(st.integers(1, 8)))
    img = Image.new("RGBA" if kind == "png" else "RGB", size, (10, 200, 30, 128))
    return encode(img, kind.upper())


@given(image_bytes())
def test_prepare_image_is_total_and_clean(data: bytes) -> None:
    """TP-U2-8: never raises; ok results are clean JPEGs within the size limit."""
    result = prepare_image(data)
    if result.status == "ok":
        assert result.image is not None and result.image.media_type == "image/jpeg"
        assert_clean_jpeg(result.image.data)
    else:
        assert result.image is None and result.reason is not None


def test_gps_exif_removed() -> None:
    """US-TRU-02 Scenario 1."""
    source = gps_jpeg()
    assert len(opened(source).getexif().get_ifd(GPS_IFD)) > 0
    result = prepare_image(source)
    assert result.status == "ok" and result.image is not None
    assert_clean_jpeg(result.image.data)
    assert b"PhoneMaker" not in result.image.data


def test_exif_orientation_applied_before_stripping() -> None:
    result = prepare_image(gps_jpeg((40, 20), orientation=6))  # rotate 90 degrees
    assert result.image is not None
    assert opened(result.image.data).size == (20, 40)


def test_large_image_shrunk_small_image_kept() -> None:
    """US-UPL-01 Scenario 4."""
    big = prepare_image(encode(Image.new("RGB", (4000, 1000), "white"), "PNG"))
    small = prepare_image(encode(Image.new("RGB", (300, 200), "white"), "PNG"))
    assert big.image is not None and opened(big.image.data).size == (1568, 392)
    assert small.image is not None and opened(small.image.data).size == (300, 200)


def test_webp_and_transparent_png_accepted() -> None:
    for data in (
        encode(Image.new("RGB", (10, 10)), "WEBP"),
        encode(Image.new("RGBA", (10, 10), (0, 0, 0, 0)), "PNG"),
    ):
        assert prepare_image(data).status == "ok"


@pytest.mark.parametrize(
    ("data", "reason"),
    [
        (b"\0" * (MAX_IMAGE_BYTES + 1), "too_large"),
        (b"hello, this is a text file renamed to .jpg", "unsupported_type"),
        (encode(Image.new("RGB", (10, 10)), "GIF"), "unsupported_type"),
        (encode(Image.new("RGB", (64, 64), "blue"), "JPEG")[:200], "unreadable"),
    ],
)
def test_rejections(data: bytes, reason: str) -> None:
    """US-UPL-01 Scenario 3."""
    result = prepare_image(data)
    assert result.status == "rejected" and result.reason == reason


def test_over_40_megapixels_rejected() -> None:
    huge = encode(Image.new("1", (8000, 5001)), "PNG")  # 40.008 MP, tiny file
    assert prepare_image(huge).reason == "unreadable"


def test_decompression_bomb_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    data = encode(Image.new("RGB", (100, 100)), "PNG")
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 1000)
    assert prepare_image(data).reason == "unreadable"
