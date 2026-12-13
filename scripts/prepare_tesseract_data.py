import json
from pathlib import Path
from PIL import Image

base = (
    Path.home()
    / "Downloads/053.대용량 손글씨 OCR 데이터/01.데이터/1.Training"
)

image_dir = base / "원천데이터/HW-OCR"
label_dir = base / "라벨링데이터/라벨/HW-OCR"

output_dir = Path.home() / "Downloads/tesseract_gt_validation"
output_dir.mkdir(parents=True, exist_ok=True)

checked = 0
saved = 0
invalid = 0
empty = 0
errors = 0

for json_path in label_dir.rglob("*.json"):
    relative = json_path.relative_to(label_dir)
    image_path = (image_dir / relative).with_suffix(".png")

    if not image_path.exists():
        continue

    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))

        with Image.open(image_path) as original:
            image = original.convert("RGB")
            width, height = image.size
            checked += 1

            for i, box in enumerate(data["bbox"]):
                text = box["data"].strip()

                if not text:
                    empty += 1
                    continue

                xs = box["x"]
                ys = box["y"]

                if (
                    not xs or not ys
                    or min(xs) < 0 or min(ys) < 0
                    or max(xs) >= width or max(ys) >= height
                ):
                    invalid += 1
                    continue

                left = min(xs)
                top = min(ys)
                right = max(xs) + 1
                bottom = max(ys) + 1

                crop = image.crop((left, top, right, bottom))

                target_dir = output_dir / relative.parent
                target_dir.mkdir(parents=True, exist_ok=True)

                filename = f"{json_path.stem}_{i+1:03d}"
                crop.save(target_dir / f"{filename}.png")

                (target_dir / f"{filename}.gt.txt").write_text(
                    text, encoding="utf-8"
                )

                saved += 1

    except Exception:
        errors += 1

print("검사한 이미지-JSON 쌍:", checked)
print("생성한 이미지:", saved)
print("제외한 경계 밖 영역:", invalid)
print("제외한 빈 텍스트:", empty)
print("처리 오류:", errors)
print("저장 위치:", output_dir)
