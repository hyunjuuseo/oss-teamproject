import json
from pathlib import Path

import cv2

from .core import (
    _prepare_pages,
    detect_text_regions,
    recognize,
)
from .regions import recrop_regions
from .text import clean_text, mark_uncertain

def restore(
    image_path: str,
    output_dir: str = "output",
    threshold: float = 0.6,
) -> dict:
    """Restore a handwritten note and save the results.

    Args:
        image_path: Path to the original JPG or PNG image.
        output_dir: Directory where the results are saved.
        threshold: Minimum confidence score between 0 and 1.

    Returns:
        A dictionary containing input_image, processed_image,
        text, threshold, results, and uncertain.

    Raises:
        FileNotFoundError: If the input image does not exist.
        ValueError: If the image format is unsupported,
            the threshold is invalid, or the original image
            would be overwritten.
    """
    source = Path(image_path)

    if not source.is_file():
        raise FileNotFoundError(image_path)

    if source.suffix.lower() not in (".jpg", ".jpeg", ".png"):
        raise ValueError("Only JPG and PNG images are supported.")

    if not 0 <= threshold <= 1:
        raise ValueError("Threshold must be between 0 and 1.")

    output = Path(output_dir)

    processed_path = output / "processed.png"
    txt_path = output / "result.txt"
    json_path = output / "result.json"

    if source.resolve() in (
        processed_path.resolve(),
        txt_path.resolve(),
        json_path.resolve(),
    ):
        raise ValueError("The original image must not be overwritten.")

    output.mkdir(parents=True, exist_ok=True)
    # 1. Image preprocessing
    processed_image, ocr_page = _prepare_pages(str(source))

    if not cv2.imwrite(str(processed_path), processed_image):
        raise OSError(f"Cannot save image: {processed_path}")

    processed = str(processed_path)

    # 2. Text region detection and recropping
    regions = detect_text_regions(processed)
    regions = recrop_regions(regions, ocr_page)

    # 3. OCR recognition
    results = recognize(regions)
    # 4. Clean recognized text
    lines = clean_text(results)

    # 5. Mark uncertain words
    text, uncertain = mark_uncertain(lines, threshold)
    # 6. Save TXT
    txt_path.write_text(text, encoding="utf-8")

    # 7. Save JSON
    data = {
        "input_image": str(source),
        "processed_image": str(processed),
        "text": text,
        "threshold": threshold,
        "results": results,
        "uncertain": uncertain,
    }

    json_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=4),
        encoding="utf-8",
    )

    return data
