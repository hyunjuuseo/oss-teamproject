import cv2
import numpy as np


def remove_noise(img):
    """Reduce isolated spots with a 3-by-3 median filter.

    Args:
        img: A two-dimensional uint8 grayscale array.

    Returns:
        numpy.ndarray: A filtered array with the original shape and dtype.

    Examples:
        >>> image = np.full((5, 5), 255, dtype=np.uint8)
        >>> image[2, 2] = 0
        >>> int(remove_noise(image)[2, 2])
        255
    """
    return cv2.medianBlur(img, 3)
