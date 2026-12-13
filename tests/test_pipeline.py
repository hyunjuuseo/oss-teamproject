import pytest
from PIL import Image

from legibly.pipeline import restore


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        restore(str(tmp_path / "missing.png"))


def test_unsupported_format(tmp_path):
    image = tmp_path / "sample.gif"
    Image.new("RGB", (10, 10)).save(image)

    with pytest.raises(ValueError, match="Only JPG and PNG"):
        restore(str(image))


@pytest.mark.parametrize("threshold", [-0.1, 1.1])
def test_invalid_threshold(tmp_path, threshold):
    image = tmp_path / "sample.png"
    Image.new("RGB", (10, 10)).save(image)

    with pytest.raises(ValueError, match="Threshold"):
        restore(str(image), threshold=threshold)


def test_prevent_original_overwrite(tmp_path):
    image = tmp_path / "processed.png"
    Image.new("RGB", (10, 10)).save(image)

    with pytest.raises(ValueError, match="must not be overwritten"):
        restore(str(image), output_dir=str(tmp_path))
def test_restore_uses_recropped_regions(tmp_path, monkeypatch):
    from legibly import pipeline

    image = tmp_path / "note.png"
    Image.new("RGB", (100, 60), "white").save(image)

    recropped = [
        {
            "image": Image.new("L", (50, 10)),
            "bbox": [10, 10, 60, 20],
        }
    ]

    def fake_recrop(regions, page):
        assert page.shape == (60, 100)
        return recropped

    def fake_recognize(regions):
        assert regions is recropped
        return []

    monkeypatch.setattr(pipeline, "recrop_regions", fake_recrop)
    monkeypatch.setattr(pipeline, "recognize", fake_recognize)

    output = tmp_path / "output"
    result = restore(str(image), output_dir=str(output))

    assert result["results"] == []
    assert (output / "processed.png").is_file()
    assert (output / "result.txt").is_file()
    assert (output / "result.json").is_file()
def test_prepare_pages_applies_sharpen(tmp_path, monkeypatch):
    import numpy as np
    from legibly import core

    image = tmp_path / "note.png"
    Image.new("RGB", (100, 60), "white").save(image)

    calls = []

    def fake_sharpen(page):
        calls.append(page.copy())
        return np.full_like(page, 123)

    monkeypatch.setattr(core, "sharpen", fake_sharpen)

    processed, ocr_page = core._prepare_pages(str(image))

    assert len(calls) == 1
    assert processed.shape == ocr_page.shape
    assert ocr_page.shape == (60, 100)
    assert np.all(ocr_page == 123)


def test_restore_saves_into_korean_output_dir(tmp_path, monkeypatch):
    from legibly import pipeline

    image = tmp_path / "필기.png"
    Image.new("RGB", (100, 60), "white").save(image)
    monkeypatch.setattr(pipeline, "recognize", lambda regions: [])

    output = tmp_path / "한글폴더" / "결과"
    result = restore(str(image), output_dir=str(output))

    assert (output / "processed.png").is_file()
    assert result["processed_image"] == str(output / "processed.png")
