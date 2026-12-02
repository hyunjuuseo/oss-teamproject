import cv2
import numpy as np


def remove_noise(img):
    """Reduce isolated spots with a 3-by-3 median filter.

    Args:
        img: A two-dimensional uint8 grayscale array.

    Returns:
        numpy.ndarray: A filtered array with the original shape and dtype.

    Raises:
        ValueError: If the input is not a two-dimensional array.

    Examples:
        >>> image = np.full((5, 5), 255, dtype=np.uint8)
        >>> image[2, 2] = 0
        >>> int(remove_noise(image)[2, 2])
        255
    """
    if img.ndim != 2:
        raise ValueError("remove_noise expects a two-dimensional grayscale image")
    return cv2.medianBlur(img, 3)
