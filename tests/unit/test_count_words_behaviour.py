# AC#1: count_words extracts tokens, lowercases, min_len filter, sorts by (-count, word)
#
# Criterion (verbatim from rationale): "AC#1: count_words extracts tokens, lowercases,
# min_len filter, sorts by (-count, word)". Full AC#1 text: count_words extracts
# `[A-Za-z0-9]+` tokens, lowercases by default, preserves case when `ignore_case=False`,
# filters by `min_len`, sorts by `(-count, word)`.

import pytest

from wordfreq.cli import count_words


def test_count_words_alphanumeric_text_extracts_tokens_expected_words():
    result = count_words("hello world 42", min_len=1)
    assert sorted(word for word, _ in result) == ["42", "hello", "world"]


@pytest.mark.parametrize(
    "text,expected_words",
    [
        ("foo_bar", ["bar", "foo"]),
        ("don't", ["don", "t"]),
        ("a-b.c", ["a", "b", "c"]),
        ("café ok", ["caf", "ok"]),
    ],
    ids=["underscore_splits", "apostrophe_splits", "hyphen_dot_split", "non_ascii_letter_splits"],
)
def test_count_words_non_token_characters_split_tokens_expected_words(text, expected_words):
    result = count_words(text, min_len=1)
    assert sorted(word for word, _ in result) == expected_words


def test_count_words_mixed_case_default_lowercases_expected_single_word():
    result = count_words("The the THE", min_len=1)
    assert result == [("the", 3)]


def test_count_words_ignore_case_false_preserves_case_expected_distinct_words():
    result = count_words("The the THE", ignore_case=False, min_len=1)
    assert sorted(result) == [("THE", 1), ("The", 1), ("the", 1)]


def test_count_words_ignore_case_false_preserves_case_expected_count_per_form():
    result = count_words("Apple apple apple", ignore_case=False, min_len=1)
    assert dict(result) == {"Apple": 1, "apple": 2}


def test_count_words_min_len_filters_short_words_expected_only_long_words():
    result = count_words("a an the cat dog", min_len=3)
    assert sorted(word for word, _ in result) == ["cat", "dog", "the"]


def test_count_words_min_len_boundary_word_equal_to_min_len_is_kept():
    result = count_words("abc ab", min_len=3)
    assert [word for word, _ in result] == ["abc"]


def test_count_words_sorts_by_descending_count_expected_most_frequent_first():
    result = count_words("b a a c c c", min_len=1)
    assert [count for _, count in result] == [3, 2, 1]


def test_count_words_tied_counts_sorted_alphabetically_expected_word_order():
    result = count_words("zebra apple mango", min_len=1)
    assert result == [("apple", 1), ("mango", 1), ("zebra", 1)]


def test_count_words_sort_key_count_then_word_expected_full_order():
    result = count_words("pear fig fig apple pear banana", min_len=1)
    assert result == [("fig", 2), ("pear", 2), ("apple", 1), ("banana", 1)]
