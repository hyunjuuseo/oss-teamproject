import numpy as np
import pytest

from legibly.filters import load_image, save_image


def test_save_image_writes_to_korean_path(tmp_path):
    folder = tmp_path / "한글폴더"
    folder.mkdir()
    path = folder / "결과.png"
    image = np.zeros((4, 6), dtype=np.uint8)
    image[1, 2] = 255

    save_image(path, image)

    loaded = load_image(path)
    assert loaded.shape == (4, 6, 3)
    assert loaded[1, 2].tolist() == [255, 255, 255]


def test_save_image_rejects_unknown_extension(tmp_path):
    with pytest.raises(OSError, match="Cannot save image"):
        save_image(tmp_path / "result.unknown", np.zeros((2, 2), dtype=np.uint8))
