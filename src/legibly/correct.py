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

def deskew(image: np.ndarray) -> np.ndarray:
    """Straighten a slightly tilted grayscale note image within +-15 degrees.

    Args:
        image (np.ndarray): 2D uint8 grayscale image array.

    Returns:
        np.ndarray: Deskewed 2D uint8 grayscale image array.
    """
    if image is None or image.size == 0:
        return np.array([], dtype=np.uint8) if image is None else image.copy()

    gray = image.copy()
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    coords = np.column_stack(np.where(thresh > 0))
    if len(coords) == 0:
        return image.copy()

    # (row, col) -> (x, y) 순서로 변환하여 최소 면적 직사각형 각도 추정
    points_xy = coords[:, ::-1].astype(np.float32)
    angle = float(cv2.minAreaRect(points_xy)[-1])

    # 추정 각도를 [-15, 15] 범위로 제한
    angle = max(-15.0, min(15.0, angle))

    # 기울기가 1도 미만이면 회전 없이 복사본 반환
    if abs(angle) < 1.0:
        return image.copy()

    h, w = gray.shape[:2]
    center = (w / 2.0, h / 2.0)
    rotation_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)

    deskewed = cv2.warpAffine(
        gray,
        rotation_matrix,
        (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=255,
    )
    return deskewed.copy()

