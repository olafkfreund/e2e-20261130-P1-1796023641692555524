# AC#3: main and `python -m wordfreq` read from sys.stdin by default when no path
# argument is given (or when path is "-"), honor --case-sensitive, --top, --min-len,
# and --json, terminate non-empty TSV output and --json output with a final "\n"
# (writing nothing for empty TSV output), and return 0 on success.

import io
import sys

import pytest

from wordfreq.cli import main


@pytest.fixture
def stdin_with(monkeypatch):
    """Replace sys.stdin with an in-memory stream holding the given text."""

    def _set(text):
        monkeypatch.setattr(sys, "stdin", io.StringIO(text))

    return _set


def test_main_reads_stdin_by_default_returns_zero(stdin_with, capsys):
    stdin_with("a a b\n")
    assert main([]) == 0


def test_main_reads_stdin_by_default_outputs_tsv(stdin_with, capsys):
    stdin_with("a a b\n")
    main([])
    assert capsys.readouterr().out == "a\t2\nb\t1\n"


def test_main_reads_stdin_when_path_is_dash(stdin_with, capsys):
    stdin_with("a a b\n")
    assert main(["-"]) == 0
    assert capsys.readouterr().out == "a\t2\nb\t1\n"


def test_main_default_lowercases_words_merges_case_variants(stdin_with, capsys):
    stdin_with("Apple apple\n")
    main([])
    assert capsys.readouterr().out == "apple\t2\n"


def test_main_case_sensitive_keeps_case_variants_separate(stdin_with, capsys):
    stdin_with("Apple apple\n")
    main(["--case-sensitive"])
    assert capsys.readouterr().out == "Apple\t1\napple\t1\n"


def test_main_top_limits_rows_to_n(stdin_with, capsys):
    stdin_with("a a a b b c\n")
    main(["--top", "2"])
    assert capsys.readouterr().out == "a\t3\nb\t2\n"


def test_main_min_len_filters_short_words(stdin_with, capsys):
    stdin_with("a bb a ccc\n")
    main(["--min-len", "2"])
    assert capsys.readouterr().out == "bb\t1\nccc\t1\n"


def test_main_tsv_output_ends_with_single_final_newline(stdin_with, capsys):
    stdin_with("x y\n")
    main([])
    out = capsys.readouterr().out
    assert out.endswith("\n") and not out.endswith("\n\n")


def test_main_empty_stdin_tsv_writes_nothing(stdin_with, capsys):
    stdin_with("")
    assert main([]) == 0
    assert capsys.readouterr().out == ""


def test_main_json_output_ends_with_final_newline(stdin_with, capsys):
    stdin_with("a a b\n")
    assert main(["--json"]) == 0
    assert capsys.readouterr().out.endswith("\n")


def test_main_json_empty_input_still_ends_with_final_newline(stdin_with, capsys):
    stdin_with("")
    assert main(["--json"]) == 0
    assert capsys.readouterr().out.endswith("\n")
