import importlib.util
import os
import sys
from types import SimpleNamespace

import pytest
from PIL import Image, ImageDraw, ImageFont

from legibly import ocr
from legibly.core import detect_text_regions
from legibly.ocr import recognize


def has_tesseract_data():
    if importlib.util.find_spec("tesserocr") is None:
        return False
    try:
        from tesserocr import PyTessBaseAPI
        data_path = os.environ.get("TESSDATA_PREFIX")
        kwargs = {"path": data_path} if data_path else {}
        with PyTessBaseAPI(lang="kor+eng", **kwargs):
            return True
    except Exception:
        return False


needs_tesseract = pytest.mark.skipif(
    not has_tesseract_data(), reason="Tesseract and kor/eng traineddata are required"
)


def save_text_note(tmp_path, lines=("Hello world",)):
    """Write printed English text and upscale it for OCR."""
    font = ImageFont.load_default()
    img = Image.new("L", (500, 70 * len(lines)), 255)
    draw = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        draw.text((20, 15 + 70 * i), line, font=font, fill=0)
    resampling = getattr(Image, "Resampling", Image)
    img = img.resize((img.width * 8, img.height * 8), resampling.NEAREST)
    path = tmp_path / "note.png"
    img.save(path)
    return str(path)


def region(bbox=(100, 200, 300, 240), ink=True):
    """A 200x40 region; with ``ink`` it has a dark mark so OCR is attempted."""
    img = Image.new("L", (200, 40), 255)
    if ink:
        ImageDraw.Draw(img).rectangle((10, 10, 40, 30), fill=0)
    return {"image": img, "bbox": list(bbox)}


class FakeIterator:
    """Stand in for Tesseract's word-level result iterator."""

    def __init__(self, words):
        self.words = list(words)
        self.index = 0

    def GetUTF8Text(self, _level):
        return self.words[self.index][0]

    def Confidence(self, _level):
        return self.words[self.index][1]

    def BoundingBox(self, _level):
        return self.words[self.index][2]

    def Next(self, _level):
        self.index += 1
        return self.index < len(self.words)


class FakeReader:
    """Stand in for the Tesseract API."""

    def __init__(self, words=(), error=None):
        self.words = list(words)
        self.error = error
        self.images = []

    def SetImage(self, image):
        self.images.append(image)

    def Recognize(self):
        if self.error:
            raise self.error

    def GetIterator(self):
        if self.error:
            raise self.error
        return FakeIterator(self.words) if self.words else None


@pytest.fixture
def use_reader(monkeypatch):
    def install(reader):
        monkeypatch.setitem(
            sys.modules,
            "tesserocr",
            SimpleNamespace(RIL=SimpleNamespace(WORD=3)),
        )
        monkeypatch.setattr(ocr, "_get_tesseract_reader", lambda: reader)
        return reader
    return install


@needs_tesseract
def test_real_engine_reads_words_line_by_line(tmp_path):
    regions = detect_text_regions(save_text_note(tmp_path, ["Hello world", "Open source"]))
    words = recognize(regions)
    assert {word["line"] for word in words} == {0, 1}
    assert all(word["text"] for word in words)


@needs_tesseract
def test_real_engine_word_has_text_confidence_and_bbox(tmp_path):
    regions = detect_text_regions(save_text_note(tmp_path))
    words = recognize(regions)
    assert words
    for word in words:
        assert set(word) == {"text", "confidence", "bbox", "line"}
        assert word["text"] and 0 <= word["confidence"] <= 1
        left, top, right, bottom = word["bbox"]
        r_left, r_top, r_right, r_bottom = regions[word["line"]]["bbox"]
        assert r_left <= left < right <= r_right
        assert r_top <= top < bottom <= r_bottom


@needs_tesseract
def test_real_engine_blank_region_returns_empty_list():
    assert recognize([region(ink=False)]) == []


def test_missing_image_path_raises_before_recognize(tmp_path):
    with pytest.raises(FileNotFoundError):
        recognize(detect_text_regions(str(tmp_path / "nope.png")))


def test_no_regions_returns_empty_list():
    assert recognize([]) == []


@pytest.mark.parametrize("bad", [
    "not a list",
    ["not a dict"],
    [{"image": "not an image", "bbox": [0, 0, 1, 1]}],
    [{"image": Image.new("L", (5, 5))}],
    [{"image": Image.new("L", (5, 5)), "bbox": [0, 0]}],
])
def test_invalid_regions_raise_value_error(bad):
    with pytest.raises(ValueError):
        recognize(bad)


def test_word_bbox_is_moved_to_original_image(use_reader):
    reader = use_reader(FakeReader([("Hi", 91.5, (20, 12, 50, 32))]))
    assert recognize([region()]) == [
        {"text": "Hi", "bbox": [120, 212, 150, 232], "confidence": 0.915, "line": 0}
    ]
    assert len(reader.images) == 1


def test_words_are_sorted_left_to_right(use_reader):
    use_reader(FakeReader([
        ("b", 90, (80, 12, 100, 32)),
        ("a", 90, (20, 12, 40, 32)),
    ]))
    assert [word["text"] for word in recognize([region()])] == ["a", "b"]


def test_bbox_is_kept_inside_region(use_reader):
    use_reader(FakeReader([("wide", 70, (0, 0, 220, 60))]))
    assert recognize([region()])[0]["bbox"] == [100, 200, 300, 240]


def test_empty_text_is_skipped(use_reader):
    use_reader(FakeReader([("  ", 90, (20, 12, 40, 32))]))
    assert recognize([region()]) == []


def test_blank_region_is_not_sent_to_engine(use_reader):
    reader = use_reader(FakeReader())
    assert recognize([region(ink=False)]) == []
    assert reader.images == []


def test_region_image_is_not_changed(use_reader):
    use_reader(FakeReader())
    reg = {"image": Image.new("RGB", (50, 20), "blue"), "bbox": [0, 0, 50, 20]}
    before = reg["image"].tobytes()
    recognize([reg])
    assert reg["image"].mode == "RGB" and reg["image"].tobytes() == before


def test_engine_error_becomes_runtime_error(use_reader):
    use_reader(FakeReader(error=ValueError("model crashed")))
    with pytest.raises(RuntimeError):
        recognize([region()])


def test_missing_tesserocr_becomes_runtime_error(monkeypatch):
    monkeypatch.setattr(ocr, "_tesseract_reader", None)
    monkeypatch.setitem(sys.modules, "tesserocr", None)
    with pytest.raises(RuntimeError, match="install legibly\\[ocr\\]"):
        recognize([region()])


def test_reader_is_created_once(monkeypatch):
    reader = FakeReader()
    monkeypatch.setattr(ocr, "_tesseract_reader", reader)
    assert ocr._get_tesseract_reader() is reader


def test_reader_omits_missing_tessdata_path(monkeypatch):
    calls = []

    class Reader:
        def __init__(self, **kwargs):
            calls.append(kwargs)

    monkeypatch.delenv("TESSDATA_PREFIX", raising=False)
    monkeypatch.setattr(ocr, "_tesseract_reader", None)
    monkeypatch.setitem(
        sys.modules,
        "tesserocr",
        SimpleNamespace(PSM=SimpleNamespace(SINGLE_LINE=7), PyTessBaseAPI=Reader),
    )

    assert isinstance(ocr._get_tesseract_reader(), Reader)
    assert calls == [{"lang": "kor+eng", "psm": 7}]
