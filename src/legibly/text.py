"""Text step of legibly: turn OCR words into tidy lines."""

import re

# A gap between two lines taller than this times the average line height starts
# a new paragraph. It is measured against line height, not the average gap, so
# a two-line note (one gap, nothing to compare it with) can still be split.
PARAGRAPH_GAP_RATIO = 1.0

# A line that starts with "-", "•" or "1." is a list item. "1.5" is not.
_LIST_MARKER = re.compile(r"^(-|•|\d+\.)(?!\d)")


def clean_text(words):
    """Group OCR words into lines and paragraphs, and join words broken at line ends.

    Words whose vertical centers fall inside the same line are put on one line,
    left to right. A gap between lines taller than the average line height
    (room for a blank line) starts a new paragraph. A word at the end of a line that ends with ``-`` is
    joined with the first word of the next line, unless the next line is a new
    paragraph or a list item (it starts with ``-``, ``•`` or ``1.``).

    Args:
        words (list[dict]): Words from ``recognize()``. Each word has
            ``text`` (str), ``confidence`` (float, 0 to 1) and
            ``bbox`` (list[int], ``[x1, y1, x2, y2]``).

    Returns:
        list[list[dict]]: Lines from top to bottom. Each line is a list of
        words with the same keys as the input. An empty list ``[]`` between
        lines marks a paragraph break. Runs of spaces inside a word are
        reduced to one, and words left with no text are dropped. A joined
        word keeps the lower confidence of its two parts and the ``bbox`` of
        its first part. The input list and its dicts are not changed.

    Examples:
        >>> words = [
        ...     {"text": "리뷰", "confidence": 0.77, "bbox": [10, 10, 60, 40]},
        ...     {"text": "sugges-", "confidence": 0.70, "bbox": [70, 10, 160, 40]},
        ...     {"text": "tion,", "confidence": 0.62, "bbox": [10, 50, 70, 80]},
        ... ]
        >>> [[w["text"] for w in line] for line in clean_text(words)]
        [['리뷰', 'suggestion,']]
    """
    tidy = []
    for word in words:
        text = " ".join(word["text"].split())
        if text:
            tidy.append({"text": text, "confidence": word["confidence"], "bbox": list(word["bbox"])})

    lines = _group_lines(tidy)
    breaks = _paragraph_breaks(lines)
    _join_hyphenated(lines, breaks)

    result = []
    for i, line in enumerate(lines):
        if not line:  # its only word was joined into the line above
            continue
        if i in breaks:
            result.append([])
        result.append(line)
    return result


def _group_lines(words):
    """Put words whose vertical center falls inside the current line on that line."""
    lines = []
    for word in sorted(words, key=lambda w: (w["bbox"][1], w["bbox"][0])):
        center = (word["bbox"][1] + word["bbox"][3]) / 2
        if lines and _top(lines[-1]) <= center <= _bottom(lines[-1]):
            lines[-1].append(word)
        else:
            lines.append([word])
    for line in lines:
        line.sort(key=lambda w: w["bbox"][0])
    return lines


def _paragraph_breaks(lines):
    """Return the indexes of lines that start a new paragraph."""
    if len(lines) < 2:
        return set()
    height = sum(_bottom(line) - _top(line) for line in lines) / len(lines)
    gaps = [_top(nxt) - _bottom(prev) for prev, nxt in zip(lines, lines[1:])]
    return {i + 1 for i, gap in enumerate(gaps) if gap > height * PARAGRAPH_GAP_RATIO}


def _join_hyphenated(lines, breaks):
    """Join a line's last word ending in "-" with the first word of the next line."""
    for i in range(len(lines) - 1):
        line, nxt = lines[i], lines[i + 1]
        if not line or not nxt or (i + 1) in breaks or _is_list_item(nxt):
            continue
        last = line[-1]
        if len(last["text"]) > 1 and last["text"].endswith("-"):
            first = nxt.pop(0)
            last["text"] = last["text"][:-1] + first["text"]
            last["confidence"] = min(last["confidence"], first["confidence"])


def _is_list_item(line):
    return bool(_LIST_MARKER.match(line[0]["text"]))


def _top(line):
    return min(w["bbox"][1] for w in line)


def _bottom(line):
    return max(w["bbox"][3] for w in line)
