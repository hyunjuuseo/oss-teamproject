"""Reproduce the OCR comparison in ocr-engine-comparison.md.

Install EasyOCR, tesserocr, and Tesseract with kor/eng traineddata, then run:
    python docs/ocr-samples/measure.py

To measure only the combined Tesseract configuration:
    python docs/ocr-samples/measure.py --tesseract-only
"""
from pathlib import Path
import argparse
import unicodedata

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from tesserocr import PSM, PyTessBaseAPI


ROOT = Path(__file__).resolve().parent
SAMPLES = {
    "ko-01": ("오늘은 도서관에서 운영체제를 공부했다.", "ko"),
    "ko-02": ("파일을 저장하고 오류를 다시 확인했다.", "ko"),
    "ko-03": ("작은 메모도 날짜와 함께 기록해 둔다.", "ko"),
    "en-01": ("Today I studied operating systems at the library.", "en"),
    "en-02": ("Save the file and check the error again.", "en"),
    "en-03": ("Keep short notes with the date.", "en"),
}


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


def generate_samples(font_path, output_dir):
    """Create six synthetic samples; the caller supplies the OFL font file."""
    output_dir.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype(str(font_path), 112)
    for sample, (text, _language) in SAMPLES.items():
        image = Image.new("L", (2300, 240), 255)
        draw = ImageDraw.Draw(image)
        color = 125 if sample.endswith("03") else 0
        bounds = draw.textbbox((0, 0), text, font=font)
        y = (240 - (bounds[3] - bounds[1])) // 2 - bounds[1]
        draw.text((40, y), text, font=font, fill=color)
        if sample.endswith("02"):
            image = image.rotate(
                2, resample=Image.Resampling.BICUBIC, fillcolor=255
            )
        elif sample.endswith("03"):
            image = image.filter(ImageFilter.GaussianBlur(radius=1))
        image.save(output_dir / f"{sample}.png")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tesseract-only", action="store_true")
    parser.add_argument("--generate", action="store_true")
    parser.add_argument("--font", type=Path)
    parser.add_argument("--samples-dir", type=Path)
    args = parser.parse_args()
    if args.generate:
        if args.font is None:
            parser.error("--generate requires --font with the Nanum Pen Script font file")
        if args.samples_dir is None:
            parser.error("--generate requires --samples-dir to preserve the committed samples")
        generate_samples(args.font, args.samples_dir)
    samples_dir = args.samples_dir or ROOT
    easy = None
    if not args.tesseract_only:
        import easyocr
        easy = easyocr.Reader(["ko", "en"], gpu=False)
    with PyTessBaseAPI(lang="kor+eng", psm=PSM.SINGLE_LINE) as tess:
        totals = {"EasyOCR": [0, 0], "Tesseract kor+eng": [0, 0]}
        print("| Sample | Ground truth | EasyOCR output | EasyOCR CER | Tesseract kor+eng output | Tesseract CER |")
        print("|---|---|---|---:|---|---:|")
        for sample, (truth, _language) in SAMPLES.items():
            image = Image.open(samples_dir / f"{sample}.png").convert("RGB")
            easy_text = (
                " ".join(easy.readtext(image, detail=0, paragraph=True))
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
                    f"| {sample} | `{markdown_cell(truth)}` | — | — | "
                    f"`{markdown_cell(tess_text)}` | {row[0]} |"
                )
            else:
                print(
                    f"| {sample} | `{markdown_cell(truth)}` | "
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
