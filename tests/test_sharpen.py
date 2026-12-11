import cv2
import numpy as np
import pytest

from legibly.filters import sharpen


def test_sharpen_increases_edge_contrast_without_mutating_input():
    image = np.full((60, 80), 215, dtype=np.uint8)
    image[10:50, 30:50] = 40
    image = cv2.GaussianBlur(image, (9, 9), sigmaX=2)
    original = image.copy()

    result = sharpen(image)

    assert result.shape == image.shape
    assert result.dtype == np.uint8
    assert cv2.Laplacian(result, cv2.CV_64F).var() > cv2.Laplacian(
        image, cv2.CV_64F
    ).var()
    np.testing.assert_array_equal(image, original)


def test_zero_strength_returns_a_copy():
    image = np.arange(12, dtype=np.uint8).reshape(3, 4)
    result = sharpen(image, amount=0)
    np.testing.assert_array_equal(result, image)
    assert not np.shares_memory(result, image)


def test_negative_strength_is_rejected():
    with pytest.raises(ValueError, match="amount"):
        sharpen(np.zeros((3, 3), dtype=np.uint8), amount=-0.5)
