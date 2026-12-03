import cv2
import numpy as np
import pytest

from legibly.correct import _estimate_skew, deskew


def _rotate_image(img: np.ndarray, angle_deg: float) -> np.ndarray:
    h, w = img.shape[:2]
    matrix = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), angle_deg, 1.0)
    return cv2.warpAffine(
        img,
        matrix,
        (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=255,
    )


def _make_text_lines_image() -> np.ndarray:
    img = np.full((180, 260), 255, dtype=np.uint8)
    img[45:53, 35:225] = 0
    img[90:98, 35:225] = 0
    img[135:143, 35:225] = 0
    return img


def test_estimate_skew_within_tolerance():
    base = _make_text_lines_image()

    pos_5 = _rotate_image(base, 5.0)
    neg_5 = _rotate_image(base, -5.0)

    est_pos = _estimate_skew(pos_5)
    est_neg = _estimate_skew(neg_5)

    assert abs(abs(est_pos) - 5.0) <= 1.0
    assert abs(abs(est_neg) - 5.0) <= 1.0


def test_deskew_straight_and_white():
    straight = _make_text_lines_image()
    white = np.full((180, 260), 255, dtype=np.uint8)

    assert abs(_estimate_skew(straight)) < 1.0

    out_straight = deskew(straight)
    out_white = deskew(white)

    assert out_straight.shape == straight.shape
    assert np.array_equal(out_straight, straight)
    assert out_straight is not straight

    assert out_white.shape == white.shape
    assert np.all(out_white == 255)
    assert out_white is not white


def test_deskew_outputs_shape_and_dtype():
    base = _make_text_lines_image()
    tilted = _rotate_image(base, 5.0)

    out = deskew(tilted)

    assert out.shape == tilted.shape
    assert out.dtype == tilted.dtype


def test_deskew_none_raises_value_error():
    with pytest.raises(ValueError):
        deskew(None)
