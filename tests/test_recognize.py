import importlib.util
import sys
from types import SimpleNamespace

import pytest
from PIL import Image, ImageDraw, ImageFont

from legibly import ocr
from legibly.core import detect_text_regions
from legibly.ocr import recognize

needs_engine = pytest.mark.skipif(
    importlib.util.find_spec("rapidocr") is None
    or importlib.util.find_spec("huggingface_hub") is None,
    reason="legibly-ocr[ocr] is required (the first run downloads the model)",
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


def output(words, cols, confs, columns=20, score=0.9):
    """What RapidOCR returns for one line with ``return_word_box=True``."""
    info = SimpleNamespace(words=words, word_cols=cols, char_confs=confs, line_txt_len=columns)
    return SimpleNamespace(word_results=(info,), scores=(score,))


class FakeEngine:
    """Stand in for RapidOCR; returns the same output for every line."""

    def __init__(self, result=None, error=None):
        self.result = result if result is not None else output([], [], [])
        self.error = error
        self.images = []

    def __call__(self, image, **kwargs):
        if self.error:
            raise self.error
        self.images.append(image)
        return self.result


@pytest.fixture
def use_engine(monkeypatch):
    def install(engine):
        monkeypatch.setattr(ocr, "_get_engine", lambda: engine)
        return engine
    return install


@needs_engine
def test_real_engine_reads_words_line_by_line(tmp_path):
    regions = detect_text_regions(save_text_note(tmp_path, ["Hello world", "Open source"]))
    words = recognize(regions)
    assert {word["line"] for word in words} == {0, 1}
    assert all(word["text"] for word in words)


@needs_engine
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
        assert (top, bottom) == (r_top, r_bottom)


@needs_engine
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


def test_words_get_text_bbox_and_lowest_char_confidence(use_engine):
    # 200 px wide region read as 20 columns: one column is 10 px.
    engine = use_engine(FakeEngine(output(
        [["안", "녕"], ["hi"]], [[2, 4], [10]], [[0.9, 0.5], [0.8]],
    )))
    assert recognize([region()]) == [
        {"text": "안녕", "bbox": [120, 200, 150, 240], "confidence": 0.5, "line": 0},
        {"text": "hi", "bbox": [200, 200, 210, 240], "confidence": 0.8, "line": 0},
    ]
    assert len(engine.images) == 1


def test_line_score_is_used_without_char_confidences(use_engine):
    use_engine(FakeEngine(output([["a", "b"]], [[0, 1]], None, score=0.42)))
    assert recognize([region()])[0]["confidence"] == 0.42


def test_bbox_is_kept_inside_region(use_engine):
    use_engine(FakeEngine(output([["w"]], [[0, 25]], [[0.9]])))
    assert recognize([region()])[0]["bbox"] == [100, 200, 300, 240]


def test_empty_result_is_skipped(use_engine):
    use_engine(FakeEngine(SimpleNamespace(word_results=(), scores=())))
    assert recognize([region()]) == []


def test_blank_word_is_skipped(use_engine):
    use_engine(FakeEngine(output([[" "]], [[3]], [[0.9]])))
    assert recognize([region()]) == []


def test_words_of_only_line_marks_are_dropped(use_engine):
    use_engine(FakeEngine(output(
        [["="], ["-", "-"], ["~", "_"], ['"'], ["a", "-", "b"], ["."]],
        [[1], [3, 4], [6, 7], [9], [11, 12, 13], [15]],
        [[0.9], [0.9, 0.9], [0.9, 0.9], [0.7], [0.9, 0.9, 0.9], [0.8]],
    )))
    assert [word["text"] for word in recognize([region()])] == ['"', "a-b", "."]


def test_blank_region_is_not_sent_to_engine(use_engine):
    engine = use_engine(FakeEngine())
    assert recognize([region(ink=False)]) == []
    assert engine.images == []


def test_line_index_counts_skipped_blank_regions(use_engine):
    use_engine(FakeEngine(output([["x"]], [[1]], [[0.9]])))
    words = recognize([region(ink=False), region()])
    assert [word["line"] for word in words] == [1]


def test_region_image_is_not_changed(use_engine):
    use_engine(FakeEngine())
    reg = {"image": Image.new("RGB", (50, 20), "blue"), "bbox": [0, 0, 50, 20]}
    before = reg["image"].tobytes()
    recognize([reg])
    assert reg["image"].mode == "RGB" and reg["image"].tobytes() == before


def test_engine_error_becomes_runtime_error(use_engine):
    use_engine(FakeEngine(error=ValueError("model crashed")))
    with pytest.raises(RuntimeError):
        recognize([region()])


def test_missing_rapidocr_becomes_runtime_error(monkeypatch):
    monkeypatch.setattr(ocr, "_engine", None)
    monkeypatch.setitem(sys.modules, "rapidocr", None)
    with pytest.raises(RuntimeError, match="install legibly-ocr\\[ocr\\]"):
        recognize([region()])


def test_failed_model_download_becomes_runtime_error(monkeypatch):
    def fail(*args, **kwargs):
        raise OSError("offline")

    monkeypatch.setattr(ocr, "_engine", None)
    monkeypatch.setitem(sys.modules, "huggingface_hub", SimpleNamespace(hf_hub_download=fail))
    monkeypatch.setitem(sys.modules, "rapidocr", SimpleNamespace(RapidOCR=object))
    with pytest.raises(RuntimeError, match="internet"):
        recognize([region()])


def test_engine_is_created_once(monkeypatch):
    engine = FakeEngine()
    monkeypatch.setattr(ocr, "_engine", engine)
    assert ocr._get_engine() is engine
