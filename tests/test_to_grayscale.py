import numpy as np

from legibly.filters import to_grayscale


def test_converts_bgr_to_one_brightness_channel():
    image = np.zeros((100, 200, 3), dtype=np.uint8)
    image[:, :100] = 255
    image[0, 0] = [255, 0, 0]
    original = image.copy()

    result = to_grayscale(image)

    assert result.shape == (100, 200)
    assert result.dtype == np.uint8
    assert result[0, 0] == 29
    assert result[1, 0] == 255
    assert result[0, -1] == 0
    np.testing.assert_array_equal(image, original)


def test_grayscale_input_is_copied():
    image = np.arange(12, dtype=np.uint8).reshape(3, 4)
    result = to_grayscale(image)
    np.testing.assert_array_equal(result, image)
    assert not np.shares_memory(result, image)
