import sys
from types import ModuleType

import pytest

from legibly.cli import main


def test_help(capsys):
    with pytest.raises(SystemExit) as error:
        main(["--help"])

    assert error.value.code == 0
    assert "--output" in capsys.readouterr().out


def test_missing_image(tmp_path, capsys):
    assert main([str(tmp_path / "nothing.jpg")]) == 1

    error = capsys.readouterr().err
    assert "Image not found" in error
    assert len(error.splitlines()) == 1


@pytest.mark.parametrize("threshold", ["2", "-0.1"])
def test_invalid_threshold(threshold, capsys):
    assert main(["note.png", "--threshold", threshold]) == 1
    assert len(capsys.readouterr().err.splitlines()) == 1


def test_non_numeric_threshold(capsys):
    with pytest.raises(SystemExit) as error:
        main(["note.png", "--threshold", "abc"])

    assert error.value.code == 1
    assert len(capsys.readouterr().err.splitlines()) == 1


def test_unsupported_format(tmp_path, capsys):
    image = tmp_path / "note.gif"
    image.touch()

    assert main([str(image)]) == 1

    error = capsys.readouterr().err
    assert "Only JPG and PNG" in error
    assert len(error.splitlines()) == 1


def test_success(tmp_path, monkeypatch, capsys):
    image = tmp_path / "note.png"
    image.touch()
    output = tmp_path / "results"

    def fake_restore(image_path, output_dir, threshold):
        assert image_path == str(image)
        assert output_dir == str(output)
        assert threshold == 0.6

        return {
            "text": "Hello\n\nWorld",
            "results": [{"text": "Hello"}],
            "uncertain": [],
            "processed_image": str(output / "processed.png"),
        }

    pipeline = ModuleType("legibly.pipeline")
    pipeline.restore = fake_restore
    monkeypatch.setitem(sys.modules, "legibly.pipeline", pipeline)

    assert main([
        str(image),
        "--output", str(output),
    ]) == 0

    text = capsys.readouterr().out
    assert "Recognized lines: 2" in text
    assert "Uncertain regions: 0" in text
    assert "result.txt" in text
    assert "result.json" in text
