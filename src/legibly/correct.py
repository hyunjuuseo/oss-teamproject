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
    gray = image.copy()

    # 글씨 획을 지운 배경 조명 추정
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))
    dilated = cv2.dilate(gray, kernel)
    background = cv2.GaussianBlur(dilated, (0, 0), sigmaX=15, sigmaY=15)
    background = np.maximum(background, 1)

    # 배경 조명 평탄화 및 CLAHE 대비 강조
    normalized = cv2.divide(gray, background, scale=255)
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_grid_size)
    enhanced = clahe.apply(normalized)
    return enhanced.copy()
