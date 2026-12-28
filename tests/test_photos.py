"""Tests for checking and resizing uploaded photos. No database needed."""

from io import BytesIO

import pytest
from PIL import Image

from app.core.photos import process_photo
from app.exceptions.item import InvalidPhotoError, PhotoTooLargeError


def make_photo(width: int, height: int) -> bytes:
    """Return the bytes of a plain JPEG photo of the given size."""
    buffer = BytesIO()
    Image.new("RGB", (width, height), "blue").save(buffer, "JPEG")
    return buffer.getvalue()


def test_empty_file_is_rejected():
    with pytest.raises(InvalidPhotoError, match="must not be empty"):
        process_photo(b"")


def test_file_that_is_not_an_image_is_rejected():
    with pytest.raises(InvalidPhotoError, match="not a valid image"):
        process_photo(b"this is not a photo")


def test_large_photo_is_scaled_to_1600_and_keeps_its_proportions():
    data, _ = process_photo(make_photo(3200, 2400))

    with Image.open(BytesIO(data)) as stored:
        assert stored.size == (1600, 1200)


def test_file_over_5_mib_is_rejected():
    too_large = b"0" * (5 * 1024 * 1024 + 1)

    with pytest.raises(PhotoTooLargeError):
        process_photo(too_large)
