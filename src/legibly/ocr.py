"""OCR functions of legibly: recognize words in segmented text regions."""
from PIL import Image, ImageOps

_easyocr_reader = None


def _get_easyocr_reader():
    """Create the EasyOCR reader once and reuse it (loading models is slow).

    Returns:
        easyocr.Reader: A reader for Korean and English.
    """
    global _easyocr_reader
    if _easyocr_reader is None:
        import easyocr  # imported here so the package loads without the models

        _easyocr_reader = easyocr.Reader(["ko", "en"], verbose=False)
    return _easyocr_reader


def recognize(regions: list[dict]) -> list[dict]:
    """Recognize handwritten text in segmented image regions.

    Args:
        regions (list[dict]): List of segmented text regions, usually the
            list returned by ``detect_text_regions()``. Each region contains
            an ``image`` (PIL.Image.Image) and a ``bbox``
            (left, top, right, bottom).

    Returns:
        list[dict]: Recognition results for each recognized word.
            Each result contains:
            - text (str): Recognized Korean, English, or numeric word.
            - bbox (list[int]): ``[left, top, right, bottom]`` of the word
              in the coordinates of the original image (the same system
              as the region ``bbox``); ``right`` and ``bottom`` are exclusive.
            - confidence (float): OCR confidence score from 0 to 1.
            - line (int): Index of the region the word came from, so
              words with the same ``line`` belong to the same text line.
            Results are kept in reading order. An empty list means no
            text was recognized.

    Raises:
        ValueError: If a text region contains invalid image data.
        RuntimeError: If the OCR engine fails to recognize text.

    Examples:
        >>> regions = [
        ...     {"image": sample_image, "bbox": [10, 20, 200, 60]}
        ... ]
        >>> recognize(regions)
        [{'text': 'Hello', 'bbox': [14, 24, 92, 56],
          'confidence': 0.95, 'line': 0}]

    Notes:
        EasyOCR is used with the Korean and English models
        (``["ko", "en"]``). The models are downloaded on the first call
        and the reader is reused after that. If EasyOCR returns several
        words in one box, the box is split by character count, so those
        word boxes are estimates. Blank (all white) regions are skipped
        without calling the engine. The original image is not changed.
    """
    if not isinstance(regions, list):
        raise ValueError("regions must be a list of dicts")
    if not regions:
        return []

    try:
        import numpy as np
    except ImportError as error:
        raise RuntimeError(
            "OCR support requires the optional dependencies; install legibly[ocr]"
        ) from error

    pad = 10  # white margin so letters at the edge are not cut off
    results = []
    for line, region in enumerate(regions):
        if not isinstance(region, dict) or not isinstance(region.get("image"), Image.Image):
            raise ValueError(f"region {line} has no PIL image under 'image'")
        bbox = region.get("bbox")
        if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
            raise ValueError(f"region {line} needs a 4-number 'bbox'")

        # Work on a padded grayscale copy; the region image is not changed.
        gray = region["image"].convert("L")
        if ImageOps.invert(gray).getbbox() is None:
            continue  # all white: nothing to read, skip the slow engine call
        image = np.array(ImageOps.expand(gray, border=pad, fill=255))
        try:
            # width_ths=0.1 stops EasyOCR from merging words into one box.
            found = _get_easyocr_reader().readtext(image, width_ths=0.1)
        except Exception as error:  # EasyOCR/PyTorch raise many error types
            raise RuntimeError(f"OCR engine failed on region {line}: {error}") from error

        # Each item is (four corner points, text, confidence); sort left to right.
        for points, text, confidence in sorted(found, key=lambda item: min(p[0] for p in item[0])):
            # Move to original-image coordinates and keep the box inside the
            # region (EasyOCR adds a margin that can reach into the padding).
            left = max(bbox[0], bbox[0] + int(min(p[0] for p in points)) - pad)
            top = max(bbox[1], bbox[1] + int(min(p[1] for p in points)) - pad)
            right = min(bbox[2], bbox[0] + int(max(p[0] for p in points)) - pad)
            bottom = min(bbox[3], bbox[1] + int(max(p[1] for p in points)) - pad)
            words = text.split()
            step = (right - left) / max(len("".join(words)), 1)
            x = left
            for i, word in enumerate(words):  # split by character count if needed
                end = right if i == len(words) - 1 else round(x + step * len(word))
                results.append({
                    "text": word,
                    "bbox": [round(x), top, end, bottom],
                    "confidence": round(float(confidence), 4),
                    "line": line,
                })
                x = end + step  # skip the space between words
    return results



