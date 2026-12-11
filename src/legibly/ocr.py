"""OCR functions of legibly: recognize words in segmented text regions."""
import os
from threading import Lock

from PIL import Image, ImageOps

_tesseract_reader = None
_reader_lock = Lock()


def _get_tesseract_reader():
    """Create a Tesseract reader for Korean and English text."""
    global _tesseract_reader
    if _tesseract_reader is not None:
        return _tesseract_reader
    try:
        from tesserocr import PSM, PyTessBaseAPI
    except ImportError as error:
        raise RuntimeError(
            "OCR support requires the optional dependency; install legibly[ocr]"
        ) from error

    data_path = os.environ.get("TESSDATA_PREFIX")
    try:
        kwargs = {"path": data_path} if data_path else {}
        _tesseract_reader = PyTessBaseAPI(lang="kor+eng", psm=PSM.SINGLE_LINE, **kwargs)
    except RuntimeError as error:
        raise RuntimeError(
            "Tesseract needs the Korean and English traineddata files; "
            "set TESSDATA_PREFIX to their directory"
        ) from error
    return _tesseract_reader


def recognize(regions: list[dict]) -> list[dict]:
    """Recognize Korean or English text in segmented image regions.

    Args:
        regions (list[dict]): Text regions containing a PIL ``image`` and a
            ``bbox`` in the original image's (left, top, right, bottom) system.

    Returns:
        list[dict]: Recognized words with text, original-image bbox,
            confidence from 0 to 1, and source line index.

    Raises:
        ValueError: If a region or its bounding box is invalid.
        RuntimeError: If Tesseract or its language data is unavailable or
            recognition fails.

    Examples:
        >>> recognize([])
        []

    Notes:
        Tesseract is installed through the optional ``ocr`` extra. Korean and
        English traineddata must also be available to Tesseract. Blank regions
        are skipped, and input images are not changed.
    """
    if not isinstance(regions, list):
        raise ValueError("regions must be a list of dicts")
    if not regions:
        return []

    prepared = []
    for line, region in enumerate(regions):
        if not isinstance(region, dict) or not isinstance(region.get("image"), Image.Image):
            raise ValueError(f"region {line} has no PIL image under 'image'")
        bbox = region.get("bbox")
        if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
            raise ValueError(f"region {line} needs a 4-number 'bbox'")

        gray = region["image"].convert("L")
        if ImageOps.invert(gray).getbbox() is None:
            continue
        prepared.append((line, bbox, gray))

    if not prepared:
        return []

    try:
        from tesserocr import RIL
    except ImportError as error:
        raise RuntimeError(
            "OCR support requires the optional dependency; install legibly[ocr]"
        ) from error

    results = []
    try:
        with _reader_lock:
            reader = _get_tesseract_reader()
            for line, bbox, image in prepared:
                reader.SetImage(image)
                reader.Recognize()
                word = reader.GetIterator()
                found = []
                while word:
                    text = (word.GetUTF8Text(RIL.WORD) or "").strip()
                    box = word.BoundingBox(RIL.WORD)
                    confidence = word.Confidence(RIL.WORD)
                    if text and box and confidence >= 0:
                        found.append((box, text, confidence))
                    if not word.Next(RIL.WORD):
                        break

                for (left, top, right, bottom), text, confidence in sorted(
                    found, key=lambda item: item[0][0]
                ):
                    word_bbox = [
                        max(bbox[0], bbox[0] + left),
                        max(bbox[1], bbox[1] + top),
                        min(bbox[2], bbox[0] + right),
                        min(bbox[3], bbox[1] + bottom),
                    ]
                    if word_bbox[0] >= word_bbox[2] or word_bbox[1] >= word_bbox[3]:
                        continue
                    results.append({
                        "text": text,
                        "bbox": word_bbox,
                        "confidence": round(min(confidence, 100) / 100, 4),
                        "line": line,
                    })
    except Exception as error:
        raise RuntimeError(f"Tesseract failed to recognize text: {error}") from error
    return results
