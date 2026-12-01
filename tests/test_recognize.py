import importlib.util
import sys

import pytest
from PIL import Image, ImageDraw, ImageFont

from legibly import ocr
from legibly.core import detect_text_regions
from legibly.ocr import recognize

needs_easyocr = pytest.mark.skipif(
    importlib.util.find_spec("easyocr") is None, reason="EasyOCR is not installed"
)


def save_text_note(tmp_path, lines=("Hello world",)):
    """Write printed text lines on a white page and return the saved path."""
    font = ImageFont.truetype("DejaVuSans.ttf", 32)
    img = Image.new("L", (500, 70 * len(lines)), 255)
    draw = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        draw.text((20, 15 + 70 * i), line, font=font, fill=0)
    path = tmp_path / "note.png"
    img.save(path)
    return str(path)


def region(bbox=(100, 200, 300, 240), ink=True):
    """A 200x40 region; with ``ink`` it has a dark mark so OCR is attempted."""
    img = Image.new("L", (200, 40), 255)
    if ink:
        ImageDraw.Draw(img).rectangle((10, 10, 40, 30), fill=0)
    return {"image": img, "bbox": list(bbox)}


def box(left, top, right, bottom):
    """Four corner points, the way EasyOCR's readtext() returns a box."""
    return [[left, top], [right, top], [right, bottom], [left, bottom]]


class FakeReader:
    """Stands in for easyocr.Reader and returns a fixed readtext() result."""

    def __init__(self, found=(), error=None):
        self.found, self.error, self.calls = list(found), error, 0

    def readtext(self, image, **kwargs):
        self.calls += 1
        if self.error:
            raise self.error
        return self.found


@pytest.fixture
def use_reader(monkeypatch):
    def install(reader):
        monkeypatch.setattr(ocr, "_get_easyocr_reader", lambda: reader)
        return reader
    return install


# --- Tests that run the real EasyOCR engine (first run downloads models) ---

@needs_easyocr
def test_real_engine_reads_words_line_by_line(tmp_path):
    regions = detect_text_regions(save_text_note(tmp_path, ["Hello world", "Open source"]))
    words = recognize(regions)
    assert {w["line"] for w in words} == {0, 1}
    assert "hello" in " ".join(w["text"] for w in words).lower()


@needs_easyocr
def test_real_engine_word_has_text_confidence_and_bbox(tmp_path):
    regions = detect_text_regions(save_text_note(tmp_path))
    words = recognize(regions)
    assert words
    for word in words:
        assert set(word) == {"text", "confidence", "bbox", "line"}
        assert word["text"] and 0 <= word["confidence"] <= 1
        left, top, right, bottom = word["bbox"]
        r_left, r_top, r_right, r_bottom = regions[word["line"]]["bbox"]
        assert r_left <= left < right <= r_right and r_top <= top < bottom <= r_bottom


@needs_easyocr
def test_real_engine_blank_region_returns_empty_list():
    assert recognize([region(ink=False)]) == []


# --- Tests that need no OCR engine ---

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


# --- Tests that replace EasyOCR with a fake reader ---

def test_word_bbox_is_moved_to_original_image(use_reader):
    use_reader(FakeReader([(box(20, 12, 50, 32), "Hi", 0.915)]))
    # pad of 10 px is removed: 100 + 20 - 10 = 110, 200 + 12 - 10 = 202
    assert recognize([region()]) == [
        {"text": "Hi", "bbox": [110, 202, 140, 222], "confidence": 0.915, "line": 0}
    ]


def test_words_are_sorted_left_to_right(use_reader):
    use_reader(FakeReader([(box(80, 12, 100, 32), "b", 0.9), (box(20, 12, 40, 32), "a", 0.9)]))
    assert [w["text"] for w in recognize([region()])] == ["a", "b"]


def test_box_with_two_words_is_split(use_reader):
    use_reader(FakeReader([(box(10, 12, 100, 32), "ab cd", 0.8)]))
    first, second = recognize([region()])
    assert (first["text"], second["text"]) == ("ab", "cd")
    assert first["bbox"][0] == 100 and second["bbox"][2] == 190
    assert first["bbox"][2] < second["bbox"][0]


def test_bbox_is_kept_inside_region(use_reader):
    use_reader(FakeReader([(box(0, 0, 220, 60), "wide", 0.7)]))  # reaches into padding
    assert recognize([region()])[0]["bbox"] == [100, 200, 300, 240]


def test_empty_text_is_skipped(use_reader):
    use_reader(FakeReader([(box(20, 12, 40, 32), "  ", 0.9)]))
    assert recognize([region()]) == []


def test_blank_region_is_not_sent_to_engine(use_reader):
    reader = use_reader(FakeReader())
    assert recognize([region(ink=False)]) == []
    assert reader.calls == 0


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


def test_missing_easyocr_becomes_runtime_error(monkeypatch):
    monkeypatch.setattr(ocr, "_easyocr_reader", None)
    monkeypatch.setitem(sys.modules, "easyocr", None)  # makes `import easyocr` fail
    with pytest.raises(RuntimeError):
        recognize([region()])


def test_reader_is_created_once_for_korean_and_english(monkeypatch):
    created = []

    class FakeEasyocr:
        class Reader(FakeReader):
            def __init__(self, langs, **kwargs):
                super().__init__()
                created.append(langs)

    monkeypatch.setattr(ocr, "_easyocr_reader", None)
    monkeypatch.setitem(sys.modules, "easyocr", FakeEasyocr)
    first = ocr._get_easyocr_reader()
    assert ocr._get_easyocr_reader() is first
    assert created == [["ko", "en"]]
