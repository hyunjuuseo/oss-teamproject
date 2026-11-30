import json
from pathlib import Path

import pytest


@pytest.mark.skip(reason="Waiting for full pipeline integration")
def test_end_to_end(tmp_path):
    from legibly.pipeline import restore

    image_path = (
        Path(__file__).parent / "fixtures" / "note.png"
    )
    output_dir = tmp_path / "results"

    assert image_path.is_file()

    result = restore(
        image_path=str(image_path),
        output_dir=str(output_dir),
        threshold=0.7,
    )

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
