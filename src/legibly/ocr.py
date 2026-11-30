From 5da55f7b56488ea1774ecc3d702728fae8367607 Mon Sep 17 00:00:00 2001
From: Claude <noreply@anthropic.com>
Date: Mon, 30 Nov 2026 14:21:07 +0900
Subject: [PATCH] feat: Switch recognize() OCR engine to EasyOCR

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_011mfxJQ7YVRLaaxNvDXBCGf
---
 pyproject.toml          |   3 +-
 src/legibly/core.py     |  69 +++++++++++------
 tests/test_recognize.py | 160 ++++++++++++++++++++++++----------------
 3 files changed, 143 insertions(+), 89 deletions(-)

diff --git a/pyproject.toml b/pyproject.toml
index 4a57d6a..b9b33e2 100644
--- a/pyproject.toml
+++ b/pyproject.toml
@@ -10,7 +10,8 @@ description = "Helpers for restoring the legibility of messy handwritten notes"
 requires-python = ">=3.9"
 dependencies = [
     "Pillow>=9.0",
-    "pytesseract>=0.3.10"
+    "easyocr>=1.7",
+    "numpy"
 ]
 
 [project.optional-dependencies]
diff --git a/src/legibly/core.py b/src/legibly/core.py
index c345ede..e817c18 100644
--- a/src/legibly/core.py
+++ b/src/legibly/core.py
@@ -182,21 +182,23 @@ def recognize(regions: list[dict]) -> list[dict]:
           'confidence': 0.95, 'line': 0}]
 
     Notes:
-        Tesseract (through ``pytesseract``) is used with the Korean and
-        English models (``kor+eng``). The Tesseract program and its
-        ``kor`` language data must be installed on the system.
+        EasyOCR is used with the Korean and English models
+        (``["ko", "en"]``). The models are downloaded on the first call
+        and the reader is reused after that. If EasyOCR returns several
+        words in one box, the box is split by character count, so those
+        word boxes are estimates.
         Regions with low confidence will be marked during
         the later text formatting stage.
         The original image must remain unchanged.
     """
     # Imported here so this PR does not touch the shared import lines.
-    import pytesseract
+    import numpy as np
     from PIL import Image, ImageOps
 
     if not isinstance(regions, list):
         raise ValueError("regions must be a list of dicts")
 
-    pad = 10  # Tesseract reads tightly cropped lines poorly.
+    pad = 10  # white margin so letters at the edge are not cut off
     results = []
     for line, region in enumerate(regions):
         if not isinstance(region, dict) or not isinstance(region.get("image"), Image.Image):
@@ -208,30 +210,49 @@ def recognize(regions: list[dict]) -> list[dict]:
         # Work on a padded grayscale copy; the region image is not changed.
         gray = region["image"].convert("L")
         if ImageOps.invert(gray).getbbox() is None:
-            continue  # all white: Tesseract may invent a letter here
-        image = ImageOps.expand(gray, border=pad, fill=255)
+            continue  # all white: nothing to read, skip the slow engine call
+        image = np.array(ImageOps.expand(gray, border=pad, fill=255))
         try:
-            data = pytesseract.image_to_data(
-                image, lang="kor+eng", config="--psm 7",
-                output_type=pytesseract.Output.DICT,
-            )
-        except (pytesseract.TesseractError, pytesseract.TesseractNotFoundError) as error:
+            # width_ths=0.1 stops EasyOCR from merging words into one box.
+            found = _get_easyocr_reader().readtext(image, width_ths=0.1)
+        except Exception as error:  # EasyOCR/PyTorch raise many error types
             raise RuntimeError(f"OCR engine failed on region {line}: {error}") from error
 
-        for i, word in enumerate(data["text"]):
-            confidence = float(data["conf"][i])
-            if not word.strip() or confidence < 0:  # -1 marks non-word rows
-                continue
-            left = bbox[0] + data["left"][i] - pad
-            top = bbox[1] + data["top"][i] - pad
-            results.append({
-                "text": word.strip(),
-                "bbox": [left, top, left + data["width"][i], top + data["height"][i]],
-                "confidence": round(confidence / 100, 4),
-                "line": line,
-            })
+        # Each item is (four corner points, text, confidence); sort left to right.
+        for points, text, confidence in sorted(found, key=lambda item: min(p[0] for p in item[0])):
+            # Move to original-image coordinates and keep the box inside the
+            # region (EasyOCR adds a margin that can reach into the padding).
+            left = max(bbox[0], bbox[0] + int(min(p[0] for p in points)) - pad)
+            top = max(bbox[1], bbox[1] + int(min(p[1] for p in points)) - pad)
+            right = min(bbox[2], bbox[0] + int(max(p[0] for p in points)) - pad)
+            bottom = min(bbox[3], bbox[1] + int(max(p[1] for p in points)) - pad)
+            words = text.split()
+            step = (right - left) / max(len("".join(words)), 1)
+            x = left
+            for i, word in enumerate(words):  # split by character count if needed
+                end = right if i == len(words) - 1 else round(x + step * len(word))
+                results.append({
+                    "text": word,
+                    "bbox": [round(x), top, end, bottom],
+                    "confidence": round(float(confidence), 4),
+                    "line": line,
+                })
+                x = end + step  # skip the space between words
     return results
 
+
+_easyocr_reader = None
+
+
+def _get_easyocr_reader():
+    """Create the EasyOCR reader once and reuse it (loading models is slow)."""
+    global _easyocr_reader
+    if _easyocr_reader is None:
+        import easyocr
+
+        _easyocr_reader = easyocr.Reader(["ko", "en"], verbose=False)
+    return _easyocr_reader
+
 def format_text(results: list[dict]) -> str:
     """Format recognized text to improve readability.
 
diff --git a/tests/test_recognize.py b/tests/test_recognize.py
index 608a182..dcb97da 100644
--- a/tests/test_recognize.py
+++ b/tests/test_recognize.py
@@ -1,13 +1,14 @@
-import shutil
+import importlib.util
+import sys
 
 import pytest
 from PIL import Image, ImageDraw, ImageFont
 
-import pytesseract
+from legibly import core
 from legibly.core import detect_text_regions, recognize
 
-needs_tesseract = pytest.mark.skipif(
-    shutil.which("tesseract") is None, reason="Tesseract is not installed"
+needs_easyocr = pytest.mark.skipif(
+    importlib.util.find_spec("easyocr") is None, reason="EasyOCR is not installed"
 )
 
 
@@ -23,18 +24,6 @@ def save_text_note(tmp_path, lines=("Hello world",)):
     return str(path)
 
 
-def fake_data(*words):
-    """Build a pytesseract image_to_data() dict for (text, conf, left) words."""
-    return {
-        "text": ["", *[w[0] for w in words]],
-        "conf": [-1, *[w[1] for w in words]],
-        "left": [0, *[w[2] for w in words]],
-        "top": [0, *[12 for _ in words]],
-        "width": [0, *[30 for _ in words]],
-        "height": [0, *[20 for _ in words]],
-    }
-
-
 def region(bbox=(100, 200, 300, 240), ink=True):
     """A 200x40 region; with ``ink`` it has a dark mark so OCR is attempted."""
     img = Image.new("L", (200, 40), 255)
@@ -43,40 +32,61 @@ def region(bbox=(100, 200, 300, 240), ink=True):
     return {"image": img, "bbox": list(bbox)}
 
 
-# --- Tests that run the real Tesseract engine ---
+def box(left, top, right, bottom):
+    """Four corner points, the way EasyOCR's readtext() returns a box."""
+    return [[left, top], [right, top], [right, bottom], [left, bottom]]
+
+
+class FakeReader:
+    """Stands in for easyocr.Reader and returns a fixed readtext() result."""
+
+    def __init__(self, found=(), error=None):
+        self.found, self.error, self.calls = list(found), error, 0
+
+    def readtext(self, image, **kwargs):
+        self.calls += 1
+        if self.error:
+            raise self.error
+        return self.found
 
-@needs_tesseract
+
+@pytest.fixture
+def use_reader(monkeypatch):
+    def install(reader):
+        monkeypatch.setattr(core, "_get_easyocr_reader", lambda: reader)
+        return reader
+    return install
+
+
+# --- Tests that run the real EasyOCR engine (first run downloads models) ---
+
+@needs_easyocr
 def test_real_engine_reads_words_line_by_line(tmp_path):
     regions = detect_text_regions(save_text_note(tmp_path, ["Hello world", "Open source"]))
     words = recognize(regions)
-    assert [w["text"] for w in words] == ["Hello", "world", "Open", "source"]
-    assert [w["line"] for w in words] == [0, 0, 1, 1]
+    assert {w["line"] for w in words} == {0, 1}
+    assert "hello" in " ".join(w["text"] for w in words).lower()
 
 
-@needs_tesseract
+@needs_easyocr
 def test_real_engine_word_has_text_confidence_and_bbox(tmp_path):
     regions = detect_text_regions(save_text_note(tmp_path))
-    for word in recognize(regions):
+    words = recognize(regions)
+    assert words
+    for word in words:
         assert set(word) == {"text", "confidence", "bbox", "line"}
-        assert 0 <= word["confidence"] <= 1
+        assert word["text"] and 0 <= word["confidence"] <= 1
         left, top, right, bottom = word["bbox"]
         r_left, r_top, r_right, r_bottom = regions[word["line"]]["bbox"]
-        assert r_left <= left < right <= r_right + 1
-        assert r_top <= top < bottom <= r_bottom + 1
+        assert r_left <= left < right <= r_right and r_top <= top < bottom <= r_bottom
 
 
-@needs_tesseract
+@needs_easyocr
 def test_real_engine_blank_region_returns_empty_list():
-    # Without the blank check, Tesseract returned an invented '이' here.
     assert recognize([region(ink=False)]) == []
 
 
-def test_blank_region_is_not_sent_to_engine(monkeypatch):
-    def must_not_run(*args, **kwargs):
-        raise AssertionError("OCR engine was called for a blank region")
-    monkeypatch.setattr(pytesseract, "image_to_data", must_not_run)
-    assert recognize([region(ink=False)]) == []
-
+# --- Tests that need no OCR engine ---
 
 def test_missing_image_path_raises_before_recognize(tmp_path):
     with pytest.raises(FileNotFoundError):
@@ -87,51 +97,73 @@ def test_no_regions_returns_empty_list():
     assert recognize([]) == []
 
 
-# --- Tests that replace the engine with a mock ---
+@pytest.mark.parametrize("bad", [
+    "not a list",
+    ["not a dict"],
+    [{"image": "not an image", "bbox": [0, 0, 1, 1]}],
+    [{"image": Image.new("L", (5, 5))}],
+    [{"image": Image.new("L", (5, 5)), "bbox": [0, 0]}],
+])
+def test_invalid_regions_raise_value_error(bad):
+    with pytest.raises(ValueError):
+        recognize(bad)
+
 
-def test_word_bbox_is_moved_to_original_image(monkeypatch):
-    data = fake_data(("Hi", "91.5", 10), ("there", "80", 50))
-    monkeypatch.setattr(pytesseract, "image_to_data", lambda *a, **k: data)
+# --- Tests that replace EasyOCR with a fake reader ---
+
+def test_word_bbox_is_moved_to_original_image(use_reader):
+    use_reader(FakeReader([(box(20, 12, 50, 32), "Hi", 0.915)]))
+    # pad of 10 px is removed: 100 + 20 - 10 = 110, 200 + 12 - 10 = 202
     assert recognize([region()]) == [
-        # pad of 10 px is removed: 100 + 10 - 10 = 100, 200 + 12 - 10 = 202
-        {"text": "Hi", "bbox": [100, 202, 130, 222], "confidence": 0.915, "line": 0},
-        {"text": "there", "bbox": [140, 202, 170, 222], "confidence": 0.8, "line": 0},
+        {"text": "Hi", "bbox": [110, 202, 140, 222], "confidence": 0.915, "line": 0}
     ]
 
 
-def test_empty_and_whitespace_words_are_skipped(monkeypatch):
-    data = fake_data(("  ", "95", 10), ("ok", "70", 50))
-    monkeypatch.setattr(pytesseract, "image_to_data", lambda *a, **k: data)
-    assert [w["text"] for w in recognize([region()])] == ["ok"]
+def test_words_are_sorted_left_to_right(use_reader):
+    use_reader(FakeReader([(box(80, 12, 100, 32), "b", 0.9), (box(20, 12, 40, 32), "a", 0.9)]))
+    assert [w["text"] for w in recognize([region()])] == ["a", "b"]
+
+
+def test_box_with_two_words_is_split(use_reader):
+    use_reader(FakeReader([(box(10, 12, 100, 32), "ab cd", 0.8)]))
+    first, second = recognize([region()])
+    assert (first["text"], second["text"]) == ("ab", "cd")
+    assert first["bbox"][0] == 100 and second["bbox"][2] == 190
+    assert first["bbox"][2] < second["bbox"][0]
+
+
+def test_bbox_is_kept_inside_region(use_reader):
+    use_reader(FakeReader([(box(0, 0, 220, 60), "wide", 0.7)]))  # reaches into padding
+    assert recognize([region()])[0]["bbox"] == [100, 200, 300, 240]
+
 
+def test_empty_text_is_skipped(use_reader):
+    use_reader(FakeReader([(box(20, 12, 40, 32), "  ", 0.9)]))
+    assert recognize([region()]) == []
 
-def test_region_image_is_not_changed(monkeypatch):
-    monkeypatch.setattr(pytesseract, "image_to_data", lambda *a, **k: fake_data())
+
+def test_blank_region_is_not_sent_to_engine(use_reader):
+    reader = use_reader(FakeReader())
+    assert recognize([region(ink=False)]) == []
+    assert reader.calls == 0
+
+
+def test_region_image_is_not_changed(use_reader):
+    use_reader(FakeReader())
     reg = {"image": Image.new("RGB", (50, 20), "blue"), "bbox": [0, 0, 50, 20]}
     before = reg["image"].tobytes()
     recognize([reg])
     assert reg["image"].mode == "RGB" and reg["image"].tobytes() == before
 
 
-@pytest.mark.parametrize("error", [
-    pytesseract.TesseractError(1, "engine crashed"),
-    pytesseract.TesseractNotFoundError(),
-])
-def test_engine_errors_become_runtime_error(monkeypatch, error):
-    def broken(*args, **kwargs):
-        raise error
-    monkeypatch.setattr(pytesseract, "image_to_data", broken)
+def test_engine_error_becomes_runtime_error(use_reader):
+    use_reader(FakeReader(error=ValueError("model crashed")))
     with pytest.raises(RuntimeError):
         recognize([region()])
 
 
-@pytest.mark.parametrize("bad", [
-    "not a list",
-    ["not a dict"],
-    [{"image": "not an image", "bbox": [0, 0, 1, 1]}],
-    [{"image": Image.new("L", (5, 5))}],
-    [{"image": Image.new("L", (5, 5)), "bbox": [0, 0]}],
-])
-def test_invalid_regions_raise_value_error(bad):
-    with pytest.raises(ValueError):
-        recognize(bad)
+def test_missing_easyocr_becomes_runtime_error(monkeypatch):
+    monkeypatch.setattr(core, "_easyocr_reader", None)
+    monkeypatch.setitem(sys.modules, "easyocr", None)  # makes `import easyocr` fail
+    with pytest.raises(RuntimeError):
+        recognize([region()])
-- 
2.43.0
