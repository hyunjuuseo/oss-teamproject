"""OCR functions of legibly: recognize words in segmented text regions."""
from threading import Lock

import numpy as np
from PIL import Image, ImageOps

# Korean handwriting recognizer: PP-OCRv5 fine-tuned on AI Hub handwriting
# data, Apache-2.0. Pinned to one revision so results do not change silently.
_MODEL_REPO = "Rebeccaaaaaaaa/korean-handwriting-rec"
_MODEL_REVISION = "5daa70e3889a5bc4a6294ca47c584d387d00b654"
_MODEL_FILE = "inference.onnx"
_DICT_FILE = "model/ppocrv5_korean_dict.txt"

# A word made only of these is a ruled line or stray stroke, not text.
_LINE_MARKS = set("-=~_‐‑‒–—―")

_engine = None
_engine_lock = Lock()


def _get_engine():
    """Create the RapidOCR recognizer with the Korean handwriting model, once."""
    global _engine
    if _engine is not None:
        return _engine
    try:
        from huggingface_hub import hf_hub_download
        from rapidocr import RapidOCR
    except ImportError as error:
        raise RuntimeError(
            "OCR support requires the optional dependency; install legibly-ocr[ocr]"
        ) from error

    try:
        model, keys = (
            hf_hub_download(_MODEL_REPO, name, revision=_MODEL_REVISION)
            for name in (_MODEL_FILE, _DICT_FILE)
        )
    except Exception as error:
        raise RuntimeError(
            "Could not download the Korean handwriting model; "
            "the first run needs internet access"
        ) from error

    _engine = RapidOCR(params={
        "Global.use_det": False,
        "Global.use_cls": False,
        "Global.log_level": "error",
        "Rec.model_path": model,
        "Rec.rec_keys_path": keys,
    })
    return _engine


def _words_in_line(output, width):
    """Split one recognized line into words with x ranges and confidences.

    The recognizer reads a line as a row of columns. ``word_results`` groups
    the characters into words where the columns have a gap, and gives each
    character's column and confidence. A word's confidence is its least
    confident character's, so one misread character marks the whole word.
    Words made only of dashes, equals signs or tildes are dropped: they are
    what the model reads from a notebook's ruled lines.
    """
    info = output.word_results[0] if output.word_results else None
    if info is None or not info.words or not info.line_txt_len:
        return []
    column = width / info.line_txt_len
    confs = info.char_confs or [[output.scores[0]] * len(chars) for chars in info.words]
    words = []
    for chars, cols, char_confs in zip(info.words, info.word_cols, confs):
        text = "".join(chars).strip()
        if not text or set(text) <= _LINE_MARKS:
            continue
        left = int(cols[0] * column)
        right = int(np.ceil((cols[-1] + 1) * column))
        confidence = float(min(char_confs))
        words.append((left, right, text, confidence))
    return words


def recognize(regions: list[dict]) -> list[dict]:
    """Recognize Korean or English handwriting in segmented text lines.

    Args:
        regions (list[dict]): Text lines from ``detect_text_regions()``, each
            with a PIL ``image`` and a ``bbox`` in the original image's
            (left, top, right, bottom) system.

    Returns:
        list[dict]: Recognized words, left to right within each line, with
            text, original-image bbox, confidence from 0 to 1, and source
            line index. A word's bbox spans its line's full height; its left
            and right edges are estimated from where the model read it.

    Raises:
        ValueError: If a region or its bounding box is invalid.
        RuntimeError: If the OCR dependencies or the model are unavailable,
            or recognition fails.

    Examples:
        >>> recognize([])
        []

    Notes:
        Uses RapidOCR with the ``korean-handwriting-rec`` model (PP-OCRv5
        fine-tuned on Korean handwriting), installed through the optional
        ``ocr`` extra. It runs on the CPU; the model (about 15 MB) is
        downloaded from Hugging Face on the first run. Each region must hold
        one line of text. Blank regions are skipped, and input images are
        not changed.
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
        prepared.append((line, bbox, np.array(gray.convert("RGB"))))

    if not prepared:
        return []

    results = []
    with _engine_lock:
        engine = _get_engine()
        try:
            for line, bbox, image in prepared:
                output = engine(image, return_word_box=True, text_score=0.0)
                for left, right, text, confidence in _words_in_line(output, image.shape[1]):
                    word_bbox = [
                        max(bbox[0], bbox[0] + left),
                        bbox[1],
                        min(bbox[2], bbox[0] + right),
                        bbox[3],
                    ]
                    if word_bbox[0] >= word_bbox[2] or word_bbox[1] >= word_bbox[3]:
                        continue
                    results.append({
                        "text": text,
                        "bbox": word_bbox,
                        "confidence": round(min(max(confidence, 0.0), 1.0), 4),
                        "line": line,
                    })
        except Exception as error:
            raise RuntimeError(f"Handwriting recognition failed: {error}") from error
    return results
