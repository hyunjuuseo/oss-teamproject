import cv2
import numpy as np
import pytest
from PIL import Image, ImageDraw

from legibly.correct import deskew
from legibly.regions import deskew_like, recrop_regions


def tilted_lines(angle=5.0):
    """Three dark text-like bars on white, rotated by ``angle`` degrees."""
    img = np.full((200, 300), 255, dtype=np.uint8)
    for y in (50, 100, 150):
        img[y:y + 12, 40:260] = 0
    matrix = cv2.getRotationMatrix2D((150, 100), angle, 1.0)
    return cv2.warpAffine(img, matrix, (300, 200), borderValue=255)


def test_deskew_like_matches_deskew_on_the_same_page():
    page = tilted_lines()
    assert np.array_equal(deskew_like(page, page), deskew(page))


def test_deskew_like_rotates_image_by_reference_angle():
    reference = tilted_lines()
    plain = reference // 2 + 100  # lighter copy with the same tilt
    straight = deskew_like(plain, reference)
    assert not np.array_equal(straight, plain)
    # After straightening, a bar's rows are dark all the way across.
    dark_rows = (straight < 160).sum(axis=1)
    assert dark_rows.max() > 200


def test_deskew_like_keeps_straight_page_and_inputs():
    page = tilted_lines(angle=0)
    before = page.copy()
    result = deskew_like(page, page)
    assert np.array_equal(result, page) and result is not page
    assert np.array_equal(page, before)


def test_deskew_like_shape_mismatch_raises_value_error():
    with pytest.raises(ValueError):
        deskew_like(np.zeros((10, 10), np.uint8), np.zeros((10, 11), np.uint8))


def page(fill=255, size=(100, 60)):
    img = Image.new("L", size, fill)
    ImageDraw.Draw(img).rectangle((10, 10, 59, 19), fill=0)
    return img


def found(bbox=(10, 10, 60, 20)):
    """A region as detect_text_regions() returns it, cut from a gray page."""
    return {"image": page(fill=128).crop(bbox), "bbox": list(bbox)}


def test_image_is_cut_from_the_new_page():
    (region,) = recrop_regions([found()], page())
    assert region["bbox"] == [10, 10, 60, 20]
    assert region["image"].size == (50, 10)
    assert region["image"].getpixel((0, 0)) == 0


def test_numpy_page_is_accepted():
    (region,) = recrop_regions([found((0, 0, 10, 5))], np.array(page()))
    assert region["image"].size == (10, 5)
    assert region["image"].getpixel((0, 0)) == 255


def test_order_and_inputs_are_kept():
    regions = [found((0, 30, 100, 40)), found((10, 10, 60, 20))]
    before = [r["image"].tobytes() for r in regions]
    new_page = page()
    result = recrop_regions(regions, new_page)
    assert [r["bbox"] for r in result] == [[0, 30, 100, 40], [10, 10, 60, 20]]
    assert [r["image"].tobytes() for r in regions] == before
    assert result[0]["bbox"] is not regions[0]["bbox"]


def test_empty_list_returns_empty_list():
    assert recrop_regions([], page()) == []


@pytest.mark.parametrize("bbox", [(90, 10, 110, 20), (10, 50, 60, 70), (-1, 0, 10, 10)])
def test_bbox_outside_page_raises_value_error(bbox):
    with pytest.raises(ValueError):
        recrop_regions([found((0, 0, 10, 10)) | {"bbox": list(bbox)}], page())


def test_non_image_raises_value_error():
    with pytest.raises(ValueError):
        recrop_regions([found()], "page.png")
