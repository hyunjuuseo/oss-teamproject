"""Region helpers of legibly: move found text lines onto another copy of the page."""
import cv2
import numpy as np
from PIL import Image

from .correct import _estimate_skew


def deskew_like(image, reference):
    """Rotate ``image`` by the same angle ``deskew()`` would use for ``reference``.

    ``deskew()`` measures the tilt best on a preprocessed page, but OCR can
    read a plainer copy better. This straightens the plain copy so that the
    boxes found on ``deskew(reference)`` land on the same words.

    Args:
        image (numpy.ndarray): 2D uint8 grayscale page to rotate, for
            example ``to_grayscale(load_image(path))``.
        reference (numpy.ndarray): 2D uint8 grayscale page of the same shape
            to measure the tilt on, for example after ``enhance_contrast()``.

    Returns:
        numpy.ndarray: A rotated copy of ``image``. ``deskew_like(page,
        page)`` equals ``deskew(page)``. The inputs are not changed.

    Raises:
        ValueError: If the two pages do not have the same shape.

    Examples:
        >>> page = np.full((60, 100), 255, dtype=np.uint8)
        >>> deskew_like(page, page).shape
        (60, 100)
    """
    if image.shape != reference.shape:
        raise ValueError("image and reference must have the same shape")
    if image.size == 0:
        return image.copy()

    # Same angle limits and rotation as deskew() in correct.py.
    angle = max(-15.0, min(15.0, _estimate_skew(reference)))
    if abs(angle) < 1.0:
        return image.copy()
    h, w = image.shape[:2]
    matrix = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), angle, 1.0)
    return cv2.warpAffine(
        image, matrix, (w, h),
        flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=255,
    )


def recrop_regions(regions, image):
    """Cut each region's box from another image of the same page, for OCR.

    Preprocessing that helps find lines (contrast, noise removal) can make
    clean strokes harder to read. Find the lines on the preprocessed page,
    then call this with a less processed copy that has the same size and
    angle, for example the grayscale page after ``deskew_like()``.

    Args:
        regions (list[dict]): Regions from ``detect_text_regions()``. Each
            has ``image`` (PIL.Image.Image) and ``bbox`` (list[int],
            ``[left, top, right, bottom]``).
        image (PIL.Image.Image | numpy.ndarray): The page to cut from. It
            must be at least as large as every ``bbox``.

    Returns:
        list[dict]: New regions in the same order with the same ``bbox``
        and ``image`` cut from ``image``. The input regions and ``image``
        are not changed.

    Raises:
        ValueError: If ``image`` is not an image, or a ``bbox`` falls
            outside it.

    Examples:
        >>> from PIL import Image
        >>> page = Image.new("L", (100, 60), 255)
        >>> regions = [{"image": Image.new("L", (50, 10)), "bbox": [10, 10, 60, 20]}]
        >>> recrop_regions(regions, page)[0]["image"].size
        (50, 10)
    """
    if isinstance(image, np.ndarray):
        image = Image.fromarray(image)
    if not isinstance(image, Image.Image):
        raise ValueError("image must be a PIL image or a numpy array")

    width, height = image.size
    result = []
    for number, region in enumerate(regions):
        left, top, right, bottom = region["bbox"]
        if not (0 <= left < right <= width and 0 <= top < bottom <= height):
            raise ValueError(f"region {number} bbox {region['bbox']} is outside the image")
        result.append({"image": image.crop((left, top, right, bottom)), "bbox": list(region["bbox"])})
    return result
