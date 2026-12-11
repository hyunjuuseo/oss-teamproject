"""Core functions of legibly. (examples for documentation)"""

import cv2
import statistics
from .regions import deskew_like
from .ocr import recognize
from .filters import load_image, to_grayscale, remove_noise, sharpen
from .correct import enhance_contrast, deskew
def resize(path, width):
    """Resize an image to the given width, keeping its aspect ratio.

    Args:
        path (str): Path to the input image file.
        width (int): Target width in pixels. Must be positive.

    Returns:
        PIL.Image.Image: The resized image. The height is computed
        from the original aspect ratio.

    Raises:
        ValueError: If ``width`` is not a positive integer.

    Examples:
        >>> resize("examples/clock.png", 200).size
        (200, 100)
    """
    raise NotImplementedError


def crop(path, box):
    """Crop an image to a rectangle.

    Args:
        path (str): Path to the input image file.
        box (tuple[int, int, int, int]): (left, top, right, bottom) in pixels.

    Returns:
        PIL.Image.Image: The cropped image.

    Examples:
        >>> crop("examples/clock.png", (0, 0, 100, 100)).size
        (100, 100)
    """
    raise NotImplementedError


def grayscale(path, out):
    """Save a grayscale copy of an image. The original file is not changed.

    Args:
        path (str): Path to the input image file.
        out (str): Path of the new grayscale file. Must differ from ``path``.

    Returns:
        str: The path of the file that was written.

    Examples:
        >>> grayscale("examples/clock.png", "clock_gray.png")
        'clock_gray.png'
    """
    raise NotImplementedError
def _prepare_pages(image_path):
    gray = to_grayscale(load_image(image_path))
    reference = remove_noise(gray)
    reference = enhance_contrast(reference)

    processed = deskew(reference)
    ocr_page = deskew_like(gray, reference)
    ocr_page = sharpen(ocr_page)

    return processed, ocr_page
def preprocess_image(image_path: str, output_path: str) -> str:
    """
    Preprocess a handwritten note image to improve readability and OCR accuracy.

    Args:
        image_path (str): Path to the input JPG or PNG image.
        output_path (str): Path to save the preprocessed image.

    Returns:
        str: Path to the saved preprocessed image.

    Raises:
        FileNotFoundError: If the input image does not exist.
        ValueError: If the input image format is not supported.

    Notes:
        Preprocessing may include grayscale conversion,
        noise reduction, contrast enhancement, and deskewing.
    """
    from pathlib import Path

    if Path(image_path).resolve() == Path(output_path).resolve():
        raise ValueError("The original image must not be overwritten.")

    image, _ = _prepare_pages(image_path)
    if not cv2.imwrite(output_path, image):
        raise OSError(f"Cannot save image: {output_path}")

    return str(output_path)
def detect_text_regions(image_path, threshold=128, min_height=5):
    """Find the handwritten text lines in a note image, top to bottom.

    A pixel darker than ``threshold`` counts as ink. Rows that contain
    ink are grouped into lines, and each line gets the smallest box that
    holds all of its ink. When lines are written so close that no empty
    row separates them, the block is cut where its ink dips well below
    the lines above and below. When three or more lines are found, lines
    less than 0.4 times as tall as the median line (the taller middle
    line when the count is even), such as the ruled lines of a notebook,
    are dropped. The input file is not changed.

    Args:
        image_path (str): Path to the image, usually the path returned by
            ``preprocess_image()``.
        threshold (int): Gray level (0-255). Pixels below it are ink.
            Defaults to 128.
        min_height (int): Lines shorter than this many pixels are treated
            as noise and dropped. Must be at least 1. Defaults to 5.

    Returns:
        list[dict]: One region per text line, sorted from top to bottom,
        in the format ``recognize()`` expects. Each region contains:
        - image (PIL.Image.Image): The line cropped from the input image.
        - bbox (list[int]): ``[left, top, right, bottom]`` in pixels;
          ``right`` and ``bottom`` are exclusive.
        An empty list means no text was found.

    Raises:
        FileNotFoundError: If ``image_path`` does not exist.
        ValueError: If the file is not an image, ``threshold`` is not in
            0-255, or ``min_height`` is less than 1.

    Examples:
        >>> from PIL import Image, ImageDraw
        >>> img = Image.new("L", (100, 60), 255)
        >>> ImageDraw.Draw(img).rectangle((10, 10, 59, 19), fill=0)
        >>> img.save("note.png")
        >>> [region["bbox"] for region in detect_text_regions("note.png")]
        [[10, 10, 60, 20]]
    """
    # Imported here so this PR does not touch the shared import lines.
    from PIL import Image, UnidentifiedImageError

    if not 0 <= threshold <= 255:
        raise ValueError("threshold must be between 0 and 255")
    if min_height < 1:
        raise ValueError("min_height must be at least 1")
    try:
        with Image.open(image_path) as opened:
            image = opened.copy()
    except UnidentifiedImageError as error:
        raise ValueError(f"not an image file: {image_path}") from error

    # Ink becomes 255, paper becomes 0.
    ink = image.convert("L").point(lambda v: 255 if v < threshold else 0)
    width, height = ink.size

    # Squash each row into one float pixel: value / 255 is the row's ink fraction.
    row_ink = ink.convert("F").resize((1, height), Image.Resampling.BOX)
    fractions = [value / 255 for value in row_ink.get_flattened_data()]
    has_ink = [f > 0 for f in fractions]

    regions = []
    top = None
    for y, inked in enumerate(has_ink + [False]):  # sentinel closes last line
        if inked and top is None:
            top = y
        elif not inked and top is not None:
            # Lines written close together touch; cut them where the ink dips.
            for start, end in _split_at_valleys(fractions[top:y], min_height):
                start, end = top + start, top + end
                if end - start < min_height:
                    continue
                box = ink.crop((0, start, width, end)).getbbox()
                if box is None:
                    continue
                bbox = [box[0], start, box[2], end]
                regions.append({"image": image.crop(bbox), "bbox": bbox})
            top = None

    # Ruled lines of a notebook come out as lines far thinner than the
    # handwriting; OCR reads them as "= - =" or made-up letters. Two lines
    # have no meaningful median, so the rule needs at least three.
    if len(regions) < 3:
        return regions
    # A notebook often has one ruled line per text line, so with an even count
    # the two middle heights are a rule and a text line. Their mean would let
    # the rules through; the higher one is a text line's height.
    heights = [bottom - top for _, top, _, bottom in (r["bbox"] for r in regions)]
    median = statistics.median_high(heights)
    return [r for r in regions if r["bbox"][3] - r["bbox"][1] >= 0.4 * median]


def _split_at_valleys(profile, min_height):
    """Cut a block of rows where the ink dips well below the lines around it.

    Returns ``(start, end)`` row spans inside ``profile``. A block that does
    not repeat at a regular line spacing is returned whole.
    """
    import numpy as np

    rows = np.asarray(profile, dtype=float)
    pitch = _line_pitch(rows, min_height)
    if pitch is None:
        return [(0, len(rows))]

    size = max(1, pitch // 8)
    smooth = np.convolve(rows, np.ones(size) / size, mode="same")
    half = pitch // 2
    cuts = []
    for y in range(half, len(rows) - half):
        if smooth[y] > smooth[y - half:y + half + 1].min():
            continue
        if cuts and y - cuts[-1] < half:  # same flat valley
            continue
        above = smooth[max(0, y - pitch):y].max()
        below = smooth[y + 1:y + pitch + 1].max()
        # Both sides must look like a line, not a descender or a stray mark.
        lines_around = min(above, below) >= 0.25 * smooth.max()
        if lines_around and smooth[y] < 0.6 * min(above, below):
            cuts.append(y)
    edges = [0] + cuts + [len(rows)]
    return list(zip(edges, edges[1:]))


def _line_pitch(rows, min_height):
    """Return the distance between repeated lines in a row profile, or None."""
    import numpy as np

    centered = rows - rows.mean()
    corr = np.correlate(centered, centered, mode="full")[len(rows) - 1:]
    if corr[0] <= 0:
        return None
    corr = corr / corr[0]
    # Skip the first hump (a line matching itself), then take the highest peak.
    start = 1
    while start < len(corr) - 1 and corr[start + 1] < corr[start]:
        start += 1
    end = len(rows) - min_height
    if end - start < 1:
        return None
    lag = start + int(np.argmax(corr[start:end]))
    if lag < 2 * min_height or corr[lag] < 0.1:
        return None
    return lag


def format_text(results: list[dict]) -> str:
    """Format recognized text to improve readability.

    Args:
        results (list[dict]): OCR recognition results.
            Each result contains recognized text, bounding box,
            and confidence score.

    Returns:
        str: Formatted text with cleaned spaces,
            organized line breaks, and paragraphs.

    Raises:
        ValueError: If the recognition results have an invalid format.

    Notes:
        The function organizes recognized text into readable paragraphs.
        It removes unnecessary spaces while preserving bullet points
        and the original reading order.
    """
    raise NotImplementedError

def clean_text(text):
    """Clean up unnecessary whitespaces and line breaks in the recognized text.

    Args:
        text (str): Raw text string obtained from handwriting recognition.

    Returns:
        str: Cleaned and formatted text string.

    Raises:
        TypeError: If the input is not a string.

    Examples:
        >>> clean_text("  Hello   World!  \n")
        'Hello World!'
    """
    raise NotImplementedError
