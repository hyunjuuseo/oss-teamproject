"""Measure the CER of legibly's recognize() on the committed samples.

Install legibly with the ocr extra, then run:
    python docs/ocr-samples/measure_recognize.py

Each sample image is passed to recognize() as one text line. The words it
returns are joined with spaces and compared with the ground truth, with and
without spaces. The Tesseract numbers come from measure.py --tesseract-only.
"""
from pathlib import Path
import csv
import unicodedata

from PIL import Image

from legibly.ocr import recognize

ROOT = Path(__file__).resolve().parent


# Same as measure.py; copied because measure.py imports tesserocr.
def normalized(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def markdown_cell(text):
    return str(text).replace("|", r"\|").replace("\n", " ")


def distance(left, right):
    previous = list(range(len(right) + 1))
    for row, char in enumerate(left, 1):
        current = [row]
        for col, other in enumerate(right, 1):
            current.append(min(current[-1] + 1, previous[col] + 1,
                               previous[col - 1] + (char != other)))
        previous = current
    return previous[-1]


def main():
    with (ROOT / "samples.csv").open(encoding="utf-8-sig", newline="") as source:
        samples = list(csv.DictReader(source))
    totals = [0, 0, 0, 0]
    print("| Sample | Output | CER | CER without spaces |")
    print("|---|---|---:|---:|")
    for sample in samples:
        image = Image.open(ROOT / sample["filename"]).convert("RGB")
        words = recognize([{"image": image, "bbox": [0, 0, image.width, image.height]}])
        text = " ".join(word["text"] for word in words)
        truth, read = normalized(sample["ground_truth"]), normalized(text)
        errors, chars = distance(truth, read), len(truth)
        truth_ns, read_ns = truth.replace(" ", ""), read.replace(" ", "")
        errors_ns, chars_ns = distance(truth_ns, read_ns), len(truth_ns)
        for index, value in enumerate((errors, chars, errors_ns, chars_ns)):
            totals[index] += value
        print(f"| {Path(sample['filename']).stem} | `{markdown_cell(text)}` | "
              f"{errors}/{chars} ({errors / chars:.1%}) | "
              f"{errors_ns}/{chars_ns} ({errors_ns / chars_ns:.1%}) |")
    errors, chars, errors_ns, chars_ns = totals
    print(f"\nOverall: {errors}/{chars} ({errors / chars:.1%}), "
          f"without spaces {errors_ns}/{chars_ns} ({errors_ns / chars_ns:.1%})")


if __name__ == "__main__":
    main()
