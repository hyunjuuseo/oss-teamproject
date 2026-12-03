import copy

import pytest

from legibly.text import clean_text


def word(text, bbox, confidence=0.9):
    return {"text": text, "confidence": confidence, "bbox": bbox}


def texts(lines):
    return [[w["text"] for w in line] for line in lines]


# normal: the example from the docstring
def test_hyphenated_word_is_joined_with_next_line():
    words = [
        word("리뷰", [10, 10, 60, 40], 0.77),
        word("sugges-", [70, 10, 160, 40], 0.70),
        word("tion,", [10, 50, 70, 80], 0.62),
    ]
    lines = clean_text(words)
    assert texts(lines) == [["리뷰", "suggestion,"]]
    joined = lines[0][1]
    assert joined["confidence"] == 0.62
    assert joined["bbox"] == [70, 10, 160, 40]


def test_words_on_one_line_are_ordered_left_to_right():
    words = [word("world", [70, 12, 130, 38]), word("hello", [10, 10, 60, 40])]
    assert texts(clean_text(words)) == [["hello", "world"]]


def test_wide_gap_between_lines_starts_a_new_paragraph():
    words = [
        word("one", [10, 10, 60, 30]),
        word("two", [10, 40, 60, 60]),
        word("three", [10, 120, 60, 140]),
        word("four", [10, 150, 60, 170]),
    ]
    assert texts(clean_text(words)) == [["one"], ["two"], [], ["three"], ["four"]]


def test_two_line_note_with_a_blank_line_is_split():
    # one gap only: an average-gap rule has nothing to compare it with
    words = [word("제목", [10, 10, 60, 30]), word("본문", [10, 60, 60, 80])]
    assert texts(clean_text(words)) == [["제목"], [], ["본문"]]


def test_title_then_evenly_spaced_body_splits_after_title():
    words = [
        word("title", [10, 10, 60, 30]),
        word("one", [10, 60, 60, 80]),
        word("two", [10, 90, 60, 110]),
    ]
    assert texts(clean_text(words)) == [["title"], [], ["one"], ["two"]]


def test_evenly_spaced_lines_stay_one_paragraph():
    words = [word("one", [10, 10, 60, 30]), word("two", [10, 40, 60, 60])]
    assert texts(clean_text(words)) == [["one"], ["two"]]


def test_hyphen_is_not_joined_across_a_paragraph_break():
    words = [
        word("one", [10, 10, 60, 30]),
        word("sugges-", [10, 40, 60, 60]),
        word("tion", [10, 120, 60, 140]),
        word("four", [10, 150, 60, 170]),
    ]
    assert texts(clean_text(words)) == [["one"], ["sugges-"], [], ["tion"], ["four"]]


@pytest.mark.parametrize("marker", ["-", "•", "1."])
def test_list_item_is_not_joined_with_line_above(marker):
    words = [
        word("sugges-", [10, 10, 60, 30]),
        word(marker, [10, 40, 20, 60]),
        word("항목", [30, 40, 80, 60]),
    ]
    assert texts(clean_text(words)) == [["sugges-"], [marker, "항목"]]


def test_number_that_is_not_a_list_marker_is_joined():
    words = [word("sugges-", [10, 10, 60, 30]), word("1.5배", [10, 40, 60, 60])]
    assert texts(clean_text(words)) == [["sugges1.5배"]]


def test_runs_of_spaces_become_one_and_blank_words_are_dropped():
    words = [word("hello   world", [10, 10, 100, 30]), word("   ", [110, 10, 130, 30])]
    assert texts(clean_text(words)) == [["hello world"]]


# boundary: nothing to clean
def test_empty_list_returns_empty_list():
    assert clean_text([]) == []


def test_input_words_are_not_changed():
    words = [word("sugges-", [10, 10, 60, 30], 0.7), word("tion", [10, 40, 60, 60], 0.5)]
    before = copy.deepcopy(words)
    clean_text(words)
    assert words == before
