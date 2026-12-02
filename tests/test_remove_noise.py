import numpy as np

from legibly.filters import remove_noise


def test_removes_one_pixel_noise_and_preserves_thick_line():
    image = np.full((25, 30), 255, dtype=np.uint8)
    image[8, 5] = 0
    image[:, 15:20] = 0
    original = image.copy()

    result = remove_noise(image)

    assert result.shape == image.shape
    assert result.dtype == np.uint8
    assert result[8, 5] == 255
    assert np.all(result[:, 15:20] == 0)
    np.testing.assert_array_equal(image, original)


def test_single_pixel_image_keeps_its_value():
    image = np.array([[42]], dtype=np.uint8)
    np.testing.assert_array_equal(remove_noise(image), image)
