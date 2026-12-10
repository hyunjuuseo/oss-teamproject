import cv2
import numpy as np
import pytest

from legibly.filters import load_image


@pytest.mark.parametrize("extension", [".jpg", ".jpeg", ".PNG"])
def test_load_image_reads_color_from_korean_path(tmp_path, extension):
    path = tmp_path / ("노트" + extension)
    original = np.zeros((12, 20, 3), dtype=np.uint8)
    original[:, :, 0] = 200
    encoded = cv2.imencode(extension.lower(), original)[1].tobytes()
    path.write_bytes(encoded)

    image = load_image(path)

    assert image.shape == (12, 20, 3)
    assert image.dtype == np.uint8
    assert image[0, 0, 0] > image[0, 0, 2]
    assert path.read_bytes() == encoded


def test_missing_file_includes_path(tmp_path):
    path = tmp_path / "missing.png"
    with pytest.raises(FileNotFoundError) as error:
        load_image(path)
    assert error.value.filename == str(path)


def test_unsupported_extension_lists_formats(tmp_path):
    path = tmp_path / "note.gif"
    path.touch()
    with pytest.raises(ValueError, match="JPG, JPEG, PNG"):
        load_image(path)


@pytest.mark.parametrize("content", [b"", b"broken image"])
def test_invalid_image(tmp_path, content):
    path = tmp_path / "broken.png"
    path.write_bytes(content)
    with pytest.raises(ValueError, match="Cannot decode"):
        load_image(path)


def test_oversized_image(tmp_path):
    path = tmp_path / "large.png"
    with path.open("wb") as stream:
        stream.truncate(10 * 1024 * 1024 + 1)
    with pytest.raises(ValueError, match="size limit"):
        load_image(path)
