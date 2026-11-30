import json
from pathlib import Path

from .core import (
    preprocess_image,
    detect_text_regions,
    recognize,
    format_text,
    clean_text,
)


def restore(
    image_path: str,
    output_dir: str = "output",
    threshold: float = 0.7,
) -> dict:
    """Restore a handwritten note and save the results."""

    source = Path(image_path)

    if not source.is_file():
        raise FileNotFoundError(image_path)

    if source.suffix.lower() not in (".jpg", ".jpeg", ".png"):
        raise ValueError("Only JPG and PNG images are supported.")

    if not 0 <= threshold <= 1:
        raise ValueError("Threshold must be between 0 and 1.")

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    processed_path = output / "processed.png"
    txt_path = output / "result.txt"
    json_path = output / "result.json"

    if source.resolve() == processed_path.resolve():
        raise ValueError("The original image must not be overwritten.")

    # 1. Image preprocessing
    processed = preprocess_image(
        str(source), str(processed_path)
    )

    # 2. Text region detection
    regions = detect_text_regions(processed)

    # 3. OCR recognition
    results = recognize(regions)

    # 4. Identify uncertain results
    uncertain = [
        item for item in results
        if item["confidence"] < threshold
    ]

    # 5. Text formatting
    formatted = format_text(results)
    text = clean_text(formatted)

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
