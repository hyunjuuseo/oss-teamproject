import copy

import pytest

from legibly.text import mark_uncertain


def word(text, confidence, bbox=(10, 10, 60, 40)):
    return {"text": text, "confidence": confidence, "bbox": list(bbox)}


# normal: the case in the issue
def test_word_below_threshold_is_marked_and_listed():
    lines = [[word("조건부", 0.9), word("확률", 0.5, (70, 10, 120, 40))]]
    text, uncertain = mark_uncertain(lines, threshold=0.6)
    assert text == "조건부 [?확률?]"
    assert uncertain == [{"line": 1, "text": "확률", "confidence": 0.5, "bbox": [70, 10, 120, 40]}]


# boundary: only "below" is marked
def test_word_at_threshold_is_not_marked():
    text, uncertain = mark_uncertain([[word("확률", 0.6)]], threshold=0.6)
    assert text == "확률"
    assert uncertain == []


def test_threshold_zero_marks_nothing():
    text, uncertain = mark_uncertain([[word("a", 0.0), word("b", 0.3)]], threshold=0)
    assert text == "a b"
    assert uncertain == []


def test_threshold_one_marks_every_word_below_one():
    text, uncertain = mark_uncertain([[word("a", 1.0), word("b", 0.99)]], threshold=1)
    assert text == "a [?b?]"
    assert [u["text"] for u in uncertain] == ["b"]


@pytest.mark.parametrize("threshold", [1.5, -0.1])
def test_threshold_out_of_range_raises_value_error(threshold):
    with pytest.raises(ValueError):
        mark_uncertain([[word("a", 0.9)]], threshold=threshold)


def test_paragraph_break_is_an_empty_line_and_counts_in_line_numbers():
    lines = [[word("one", 0.9)], [], [word("two", 0.2)]]
    text, uncertain = mark_uncertain(lines)
    assert text == "one\n\n[?two?]"
    assert uncertain[0]["line"] == 3


def test_empty_input_returns_empty_text_and_list():
    assert mark_uncertain([]) == ("", [])


def test_input_lines_are_not_changed():
    lines = [[word("a", 0.1)]]
    before = copy.deepcopy(lines)
    _, uncertain = mark_uncertain(lines)
    uncertain[0]["bbox"].append(99)
    assert lines == before
