import cv2
import numpy as np

from legibly.correct import deskew, enhance_contrast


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


def test_enhance_contrast_gradient_reduces_left_right_diff():
    x = np.linspace(30, 220, 200, dtype=np.float32)
    grad = np.tile(x, (120, 1))
    grad[55:65, 40:160] = 10.0
    img = np.clip(grad, 0, 255).astype(np.uint8)

    before_diff = abs(float(img[:, :40].mean()) - float(img[:, 160:].mean()))
    out = enhance_contrast(img)
    after_diff = abs(float(out[:, :40].mean()) - float(out[:, 160:].mean()))

    assert out.shape == img.shape
    assert out.dtype == img.dtype
    assert after_diff < before_diff


def test_enhance_contrast_uniform_and_input_unchanged():
    for val in (0, 128, 255):
        img = np.full((100, 100), val, dtype=np.uint8)
        out = enhance_contrast(img)
        assert out.shape == img.shape
        assert out.dtype == img.dtype

    sample = np.full((80, 120), 180, dtype=np.uint8)
    sample[35:45, 20:100] = 40
    snapshot = sample.copy()
    _ = enhance_contrast(sample)
    assert np.array_equal(sample, snapshot)
