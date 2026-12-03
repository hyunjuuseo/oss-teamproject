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
