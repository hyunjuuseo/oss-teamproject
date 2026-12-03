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


def _estimate_skew(image: np.ndarray) -> float:
    """Estimate text skew angle (in degrees) using horizontal projection profile.

    Searches candidate angles in [-15.0, 15.0] and returns the angle that maximizes
    the variance of the horizontal projection profile.
    """
    if image is None:
        raise ValueError("Input image must not be None.")
    if image.size == 0:
        return 0.0

    gray = image.copy()
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    # 흰 이미지 등 전경(글자/객체) 픽셀이 없는 경우
    if not np.any(thresh > 0):
        return 0.0

    h, w = thresh.shape[:2]
    center = (w / 2.0, h / 2.0)

    best_angle = 0.0
    max_variance = -1.0

    # -15° ~ +15° 범위 탐색 (0.5° 간격)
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
        # 행별 전경 픽셀 합(수평 투영 프로파일)의 분산 계산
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

    # 추정 각도를 [-15, 15] 범위로 제한
    angle = max(-15.0, min(15.0, angle))

    # 기울기가 1도 미만이면 회전 없이 복사본 반환
    if abs(angle) < 1.0:
        return image.copy()

    gray = image.copy()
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
