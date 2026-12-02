import cv2
import numpy as np


def sharpen(img, amount=1.0):
    """Sharpen a deskewed grayscale image before OCR.

    Args:
        img: A two-dimensional uint8 grayscale array.
        amount: Nonnegative strength of the unsharp mask.

    Returns:
        numpy.ndarray: A sharpened array with the original shape and dtype.

    Raises:
        ValueError: If amount is negative.

    Examples:
        >>> sharpen(np.zeros((3, 4), dtype=np.uint8)).shape
        (3, 4)
    """
    if amount < 0:
        raise ValueError("amount must be nonnegative")
    if amount == 0:
        return img.copy()

    # A one-pixel sigma targets fine stroke edges on the current image scale.
    blurred = cv2.GaussianBlur(img, (0, 0), sigmaX=1.0)
    return cv2.addWeighted(img, 1 + amount, blurred, -amount, 0)
