import cv2
import numpy as np


def to_grayscale(img):
    """Convert a BGR image to a single brightness channel.

    Args:
        img: A uint8 BGR or two-dimensional grayscale array.

    Returns:
        numpy.ndarray: A new two-dimensional uint8 array.

    Examples:
        >>> to_grayscale(np.zeros((2, 3, 3), dtype=np.uint8)).shape
        (2, 3)
    """
    if img.ndim == 2:
        return img.copy()
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
