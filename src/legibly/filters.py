from pathlib import Path

import cv2
import numpy as np


def load_image(path):
    """Load a JPG, JPEG, or PNG file as a BGR image.

    The path is opened before its extension is checked, so missing files
    raise FileNotFoundError regardless of their extension.

    Args:
        path: Path to an image file of at most 10 MiB.

    Returns:
        numpy.ndarray: A uint8 array with shape (height, width, 3).

    Raises:
        FileNotFoundError: If the path does not exist.
        IsADirectoryError: If the OS reports that the path is a directory.
        PermissionError: If the OS denies access, including for directory
            paths on Windows.
        ValueError: If the extension is unsupported, the file is too large,
            or OpenCV cannot decode it.

    Examples:
        >>> image = load_image("notes.png")
        >>> image.shape[2]
        3
    """
    path = Path(path)
    limit = 10 * 1024 * 1024
    with path.open("rb") as image_file:
        if path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
            raise ValueError(f"Supported image formats: JPG, JPEG, PNG ({path})")
        data = image_file.read(limit + 1)

    if len(data) > limit:
        raise ValueError(f"Image exceeds the 10 MiB size limit: {path}")
    if not data:
        raise ValueError(f"Cannot decode image: {path}")
    try:
        image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
    except cv2.error as error:
        raise ValueError(f"Cannot decode image: {path}") from error
    if image is None:
        raise ValueError(f"Cannot decode image: {path}")
    return image


def save_image(path, img):
    """Save an image array to a file, even when the path has Korean characters.

    ``cv2.imwrite()`` cannot write to a non-ASCII path on Windows, so the
    image is encoded in memory and the bytes are written with Python.

    Args:
        path: Path of the file to write. Its extension (for example
            ``.png``) chooses the format.
        img (numpy.ndarray): A uint8 grayscale or BGR image array.

    Raises:
        OSError: If OpenCV cannot encode the image for that extension or
            the file cannot be written.

    Examples:
        >>> save_image("결과.png", np.zeros((2, 3), dtype=np.uint8))
        >>> load_image("결과.png").shape
        (2, 3, 3)
    """
    path = Path(path)
    try:
        ok, encoded = cv2.imencode(path.suffix, img)
    except cv2.error as error:
        raise OSError(f"Cannot save image: {path}") from error
    if not ok:
        raise OSError(f"Cannot save image: {path}")
    path.write_bytes(encoded.tobytes())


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