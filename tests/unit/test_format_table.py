# Criterion (AC#2): format_table formats rows as word\tcount lines and returns ''
# for empty input. Rows are joined with \n and there is no trailing newline.

from wordfreq.cli import format_table


def test_format_table_rows_formatted_as_tab_separated_word_and_count():
    rows = [("the", 3), ("cat", 1)]

    result = format_table(rows)

    assert result.split("\n")[0] == "the\t3"


def test_format_table_multiple_rows_joined_with_newline():
    rows = [("the", 3), ("cat", 1)]

    result = format_table(rows)

    assert result == "the\t3\ncat\t1"


def test_format_table_output_has_no_trailing_newline():
    rows = [("the", 3), ("cat", 1)]

    result = format_table(rows)

    assert not result.endswith("\n")


def test_format_table_empty_input_returns_empty_string():
    result = format_table([])

    assert result == ""
