"""Reproduce the OCR comparison in ocr-engine-comparison.md.

Install EasyOCR, tesserocr, and Tesseract with kor/eng traineddata, then run:
    python docs/ocr-samples/measure.py

To measure only the combined Tesseract configuration:
    python docs/ocr-samples/measure.py --tesseract-only

To compare your own PNG samples, create a CSV manifest and run:
    python docs/ocr-samples/measure.py --manifest samples.csv --samples-dir images
"""
from pathlib import Path
import argparse
import csv
import unicodedata
import numpy as np

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from tesserocr import PSM, PyTessBaseAPI


ROOT = Path(__file__).resolve().parent
DEFAULT_MANIFEST = ROOT / "samples.csv"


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


def read_manifest(path):
    """Read image names, ground truths, languages, and synthetic variants."""
    required = {"filename", "ground_truth", "language", "variation"}
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f"manifest must contain: {', '.join(sorted(required))}")
        samples = list(reader)
    if not samples:
        raise ValueError("manifest has no samples")
    filenames = set()
    for sample in samples:
        filename = Path(sample["filename"])
        if filename.name != sample["filename"] or filename.suffix.lower() != ".png":
            raise ValueError("manifest filenames must be local PNG file names")
        if filename.name in filenames:
            raise ValueError(f"duplicate sample filename: {filename.name}")
        filenames.add(filename.name)
        if not sample["ground_truth"] or sample["language"] not in {"ko", "en"}:
            raise ValueError(f"invalid ground truth or language for {filename.name}")
        if sample["variation"] not in {"plain", "tilted", "soft"}:
            raise ValueError(f"invalid variation for {filename.name}")
    return samples


def generate_samples(samples, font_path, output_dir):
    """Create synthetic samples; the caller supplies the OFL font file."""
    output_dir.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype(str(font_path), 112)
    for sample in samples:
        image = Image.new("L", (2300, 240), 255)
        draw = ImageDraw.Draw(image)
        color = 125 if sample["variation"] == "soft" else 0
        bounds = draw.textbbox((0, 0), sample["ground_truth"], font=font)
        y = (240 - (bounds[3] - bounds[1])) // 2 - bounds[1]
        draw.text((40, y), sample["ground_truth"], font=font, fill=color)
        if sample["variation"] == "tilted":
            image = image.rotate(
                2, resample=Image.Resampling.BICUBIC, fillcolor=255
            )
        elif sample["variation"] == "soft":
            image = image.filter(ImageFilter.GaussianBlur(radius=1))
        image.save(output_dir / sample["filename"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tesseract-only", action="store_true")
    parser.add_argument("--generate", action="store_true")
    parser.add_argument("--font", type=Path)
    parser.add_argument("--samples-dir", type=Path)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args()
    samples = read_manifest(args.manifest)
    if args.generate:
        if args.font is None:
            parser.error("--generate requires --font with the Nanum Pen Script font file")
        if args.samples_dir is None:
            parser.error("--generate requires --samples-dir to preserve the committed samples")
        if args.samples_dir.resolve() == ROOT.resolve():
            parser.error("--samples-dir cannot be the directory containing the committed samples")
        generate_samples(samples, args.font, args.samples_dir)
    samples_dir = args.samples_dir or ROOT
    easy = None
    if not args.tesseract_only:
        import easyocr
        easy = easyocr.Reader(["ko", "en"], gpu=False)
    with PyTessBaseAPI(lang="kor+eng", psm=PSM.SINGLE_LINE) as tess:
        totals = {"EasyOCR": [0, 0], "Tesseract kor+eng": [0, 0]}
        print("| Sample | Ground truth | EasyOCR output | EasyOCR CER | Tesseract kor+eng output | Tesseract CER |")
        print("|---|---|---|---:|---|---:|")
        for sample in samples:
            name = Path(sample["filename"]).stem
            truth = sample["ground_truth"]
            image = Image.open(samples_dir / sample["filename"]).convert("RGB")
            easy_text = (
                " ".join(easy.readtext(
    np.array(image),
    detail=0,
    paragraph=True
))
                if easy else None
            )
            tess.SetImage(image)
            tess_text = (tess.GetUTF8Text() or "").strip()
            row = []
            engine_results = [("Tesseract kor+eng", tess_text)]
            if easy_text is not None:
                engine_results.insert(0, ("EasyOCR", easy_text))
            for engine, text in engine_results:
                errors = distance(normalized(truth), normalized(text))
                denominator = len(normalized(truth))
                totals[engine][0] += errors
                totals[engine][1] += denominator
                row.append(f"{errors}/{denominator} ({errors / denominator:.1%})")
            if easy_text is None:
                print(
                    f"| {name} | `{markdown_cell(truth)}` | — | — | "
                    f"`{markdown_cell(tess_text)}` | {row[0]} |"
                )
            else:
                print(
                    f"| {name} | `{markdown_cell(truth)}` | "
                    f"`{markdown_cell(easy_text)}` | {row[0]} | "
                    f"`{markdown_cell(tess_text)}` | {row[1]} |"
                )
        print("\n| Engine | Overall CER |\n|---|---:|")
        for engine, (errors, chars) in totals.items():
            if chars == 0:
                continue
            print(f"| {engine} | {errors}/{chars} ({errors / chars:.1%}) |")


if __name__ == "__main__":
    main()
