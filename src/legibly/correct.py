import cv2
import numpy as np


def enhance_contrast(
    image: np.ndarray,
    clip_limit: float = 2.0,
    tile_grid_size: tuple[int, int] = (8, 8),
) -> np.ndarray:
    """Even out uneven lighting and shadows and sharpen text contrast.

    Args:
        image (np.ndarray): 2D uint8 grayscale image array.
        clip_limit (float): Contrast limit for CLAHE. Defaults to 2.0.
        tile_grid_size (tuple[int, int]): Grid size for CLAHE. Defaults to (8, 8).

    Returns:
        np.ndarray: Contrast-enhanced 2D uint8 grayscale image array.
    """
    # 글씨 획을 지운 배경 조명 추정
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))
    dilated = cv2.dilate(image, kernel)
    background = cv2.GaussianBlur(dilated, (0, 0), sigmaX=15, sigmaY=15)
    background = np.maximum(background, 1)

    # 배경 조명 평탄화 및 CLAHE 대비 강조
    normalized = cv2.divide(image, background, scale=255)
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_grid_size)
    return clahe.apply(normalized)

def _estimate_skew(image: np.ndarray) -> float:
    """Estimate the correction angle of text skew in degrees.

    Searches candidate angles in [-15.0, 15.0] and returns the angle
    that maximizes the variance of the horizontal projection profile.

    Args:
        image (np.ndarray): 2D uint8 grayscale image array.

    Returns:
        float: Correction angle in degrees to pass to deskew().
            The returned angle is the rotation correction angle,
            not the original image tilt angle.
    """
    if image is None:
        raise ValueError("Input image must not be None.")
    if image.size == 0:
        return 0.0

    _, thresh = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    if not np.any(thresh > 0):
        return 0.0

    h, w = thresh.shape[:2]
    center = (w / 2.0, h / 2.0)

    best_angle = 0.0
    max_variance = -1.0

    for raw_angle in np.arange(-15.0, 15.5, 0.5):
        angle = float(raw_angle)
        rotation_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(
            thresh,
            rotation_matrix,
            (w, h),
            flags=cv2.INTER_NEAREST,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=0,
        )
        projection = np.sum(rotated > 0, axis=1, dtype=np.float64)
        variance = float(np.var(projection))

        if variance > max_variance:
            max_variance = variance
            best_angle = angle

    return best_angle


def deskew(image: np.ndarray) -> np.ndarray:
    """Straighten a slightly tilted grayscale note image within +-15 degrees.

    Args:
        image (np.ndarray): 2D uint8 grayscale image array.

    Returns:
        np.ndarray: Deskewed 2D uint8 grayscale image array.

    Raises:
        ValueError: If ``image`` is ``None``.
    """
    if image is None:
        raise ValueError("Input image must not be None.")
    if image.size == 0:
        return image.copy()

    angle = _estimate_skew(image)
    angle = max(-15.0, min(15.0, angle))

    if abs(angle) < 1.0:
        return image.copy()

    h, w = image.shape[:2]
    center = (w / 2.0, h / 2.0)
    rotation_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)

    deskewed = cv2.warpAffine(
        image,
        rotation_matrix,
        (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=255,
    )
    return deskewed.copy()
