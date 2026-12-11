import pytest
from PIL import Image, ImageDraw

from legibly.core import detect_text_regions


def save_note(tmp_path, rectangles=(), size=(200, 100), mode="L", fill="black"):
    """Draw filled rectangles on a white page and return the saved path."""
    img = Image.new(mode, size, "white")
    draw = ImageDraw.Draw(img)
    for rect in rectangles:
        draw.rectangle(rect, fill=fill)
    path = tmp_path / "note.png"
    img.save(path)
    return str(path)


def bboxes(regions):
    return [region["bbox"] for region in regions]


def test_two_lines_are_found_top_to_bottom(tmp_path):
    path = save_note(tmp_path, [(20, 50, 149, 64), (10, 10, 99, 24)])
    assert bboxes(detect_text_regions(path)) == [[10, 10, 100, 25], [20, 50, 150, 65]]


def test_region_image_matches_bbox(tmp_path):
    path = save_note(tmp_path, [(30, 40, 79, 49)])
    (region,) = detect_text_regions(path)
    assert region["image"].size == (50, 10)


def test_blank_page_returns_empty_list(tmp_path):
    assert detect_text_regions(save_note(tmp_path)) == []


def test_line_touching_bottom_edge_is_kept(tmp_path):
    path = save_note(tmp_path, [(0, 90, 199, 99)])
    assert bboxes(detect_text_regions(path)) == [[0, 90, 200, 100]]


def test_specks_shorter_than_min_height_are_dropped(tmp_path):
    path = save_note(tmp_path, [(5, 5, 7, 7), (10, 30, 99, 44)])  # 3 px speck
    assert bboxes(detect_text_regions(path)) == [[10, 30, 100, 45]]
    assert len(detect_text_regions(path, min_height=1)) == 2


def test_ruled_lines_much_thinner_than_text_are_dropped(tmp_path):
    text = [(10, 10, 189, 29), (10, 50, 189, 69), (10, 90, 189, 109)]  # 20 px tall
    rules = [(0, 38, 199, 43), (0, 78, 199, 83)]  # 6 px tall, under 0.4 * 20
    path = save_note(tmp_path, text + rules, size=(200, 120))
    assert bboxes(detect_text_regions(path)) == [
        [10, 10, 190, 30], [10, 50, 190, 70], [10, 90, 190, 110],
    ]


@pytest.mark.parametrize("count", [2, 3])
def test_ruled_lines_are_dropped_when_as_many_as_text_lines(tmp_path, count):
    # One ruled line under each text line, so the line count is even and half
    # the lines are rules. The mean of the two middle heights would be 13 px,
    # and 0.4 * 13 is under 6, so the rules would be kept.
    text = [(10, 10 + 40 * i, 189, 29 + 40 * i) for i in range(count)]  # 20 px tall
    rules = [(0, 38 + 40 * i, 199, 43 + 40 * i) for i in range(count)]  # 6 px tall
    path = save_note(tmp_path, text + rules, size=(200, 40 * count + 10))
    assert bboxes(detect_text_regions(path)) == [
        [10, top, 190, bottom + 1] for _, top, _, bottom in text
    ]


def test_short_line_half_as_tall_is_kept(tmp_path):
    # A line of small digits, like a date, is about half as tall as the others.
    rects = [(10, 10, 189, 29), (10, 45, 99, 54), (10, 70, 189, 89)]
    path = save_note(tmp_path, rects, size=(200, 100))
    assert len(detect_text_regions(path)) == 3


def test_rgb_image_is_accepted_and_file_not_changed(tmp_path):
    path = save_note(tmp_path, [(10, 10, 59, 19)], mode="RGB", fill=(0, 0, 255))
    before = open(path, "rb").read()
    assert bboxes(detect_text_regions(path)) == [[10, 10, 60, 20]]
    assert open(path, "rb").read() == before


def test_light_gray_ink_follows_threshold(tmp_path):
    path = save_note(tmp_path, [(10, 10, 59, 19)], fill=180)
    assert detect_text_regions(path) == []
    assert bboxes(detect_text_regions(path, threshold=200)) == [[10, 10, 60, 20]]


def test_missing_file_raises_file_not_found(tmp_path):
    with pytest.raises(FileNotFoundError):
        detect_text_regions(str(tmp_path / "nope.png"))


def test_non_image_file_raises_value_error(tmp_path):
    path = tmp_path / "note.txt"
    path.write_text("not an image")
    with pytest.raises(ValueError):
        detect_text_regions(str(path))


def test_thin_stroke_between_lines_does_not_join_them(tmp_path):
    # Two lines joined by a 2 px wide stroke, so no empty row separates them.
    lines = [(10, 10, 499, 24), (10, 40, 499, 54)]
    path = save_note(tmp_path, lines + [(100, 25, 101, 39)], size=(1000, 70))
    (first, second) = bboxes(detect_text_regions(path))
    assert first[1] == 10 and 25 <= first[3] <= 40
    assert first[3] == second[1] and second[3] == 55


def test_touching_lines_are_cut_where_ink_dips(tmp_path):
    # Three 25 px lines, 40 px apart, joined by 50 px wide strokes (5% of the width),
    # so every row from the first line to the last has ink.
    lines = [(10, 10, 499, 34), (10, 50, 499, 74), (10, 90, 499, 114)]
    joins = [(100, 35, 149, 49), (300, 75, 349, 89)]
    path = save_note(tmp_path, lines + joins, size=(1000, 130))
    found = bboxes(detect_text_regions(path))
    assert len(found) == 3
    for (left, top, right, bottom), box in zip(lines, found):
        assert box[0] == left and box[2] == right + 1
        assert box[1] <= top and bottom < box[3] <= top + 40


def test_one_tall_line_is_not_cut(tmp_path):
    path = save_note(tmp_path, [(10, 10, 499, 69)], size=(1000, 90))
    assert bboxes(detect_text_regions(path)) == [[10, 10, 500, 70]]


def test_line_with_descender_is_not_cut(tmp_path):
    # A 25 px line with a 20 px wide descender hanging 20 px below it, like "p".
    path = save_note(tmp_path, [(10, 10, 499, 34), (200, 35, 219, 54)], size=(1000, 70))
    assert bboxes(detect_text_regions(path)) == [[10, 10, 500, 55]]


@pytest.mark.parametrize("kwargs", [{"threshold": 256}, {"threshold": -1}, {"min_height": 0}])
def test_bad_arguments_raise_value_error(tmp_path, kwargs):
    with pytest.raises(ValueError):
        detect_text_regions(save_note(tmp_path), **kwargs)
