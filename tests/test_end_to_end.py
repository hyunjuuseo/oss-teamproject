import hashlib
import json
from pathlib import Path

import pytest
from PIL import Image


SAMPLES = Path(__file__).resolve().parents[1] / "samples"


@pytest.mark.parametrize(
    "filename",
    ["note1.png", "note2.png", "note3.jpg"],
)
@pytest.mark.xfail(
    raises=NotImplementedError,
    strict=True,
    reason="Waiting for full pipeline integration",
)
def test_end_to_end(tmp_path, filename):
    from legibly.pipeline import restore

    image_path = SAMPLES / filename
    output_dir = tmp_path / "results"

    assert image_path.is_file()

    original_hash = hashlib.sha256(
        image_path.read_bytes()
    ).hexdigest()

    try:
        result = restore(
            image_path=str(image_path),
            output_dir=str(output_dir),
        )
    finally:
        current_hash = hashlib.sha256(
            image_path.read_bytes()
        ).hexdigest()
        assert original_hash == current_hash

    assert (output_dir / "processed.png").is_file()
    assert (output_dir / "result.txt").is_file()
    assert (output_dir / "result.json").is_file()

    text = (output_dir / "result.txt").read_text(
        encoding="utf-8"
    )

    data = json.loads(
        (output_dir / "result.json").read_text(
            encoding="utf-8"
        )
    )

    assert text.strip()
    assert text == result["text"]
    assert data["text"] == text
    assert isinstance(data["results"], list)
    assert data["results"]

    for item in data["results"]:
        assert isinstance(item["text"], str)
        assert len(item["bbox"]) == 4
        assert 0 <= item["confidence"] <= 1


def test_missing_file(tmp_path):
    from legibly.pipeline import restore

    with pytest.raises(FileNotFoundError):
        restore(
            str(tmp_path / "missing.png"),
            output_dir=str(tmp_path / "results"),
        )


def test_unsupported_format(tmp_path):
    from legibly.pipeline import restore

    image_path = tmp_path / "sample.gif"
    Image.new("RGB", (100, 100)).save(image_path)

    with pytest.raises(ValueError):
        restore(
            str(image_path),
            output_dir=str(tmp_path / "results"),
        )


@pytest.mark.xfail(
    raises=NotImplementedError,
    strict=True,
    reason="Waiting for image preprocessing implementation",
)
def test_corrupted_image(tmp_path):
    from legibly.pipeline import restore

    image_path = tmp_path / "broken.png"
    image_path.write_bytes(b"invalid image data")

    with pytest.raises((OSError, ValueError)):
        restore(
            str(image_path),
            output_dir=str(tmp_path / "results"),
        )
