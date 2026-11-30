"""Unit and CLI tests for the wordfreq package."""

from __future__ import annotations

import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

from wordfreq.cli import count_words, format_table, main

REPO_ROOT = Path(__file__).resolve().parent.parent
SUBPROCESS_TIMEOUT = 60


def _write_sample(tmp_path: Path, text: str) -> Path:
    sample = tmp_path / "sample.txt"
    sample.write_text(text, encoding="utf-8")
    return sample


# --- count_words -----------------------------------------------------------


def test_count_words_basic_ranking() -> None:
    text = "Apple banana apple, cherry! Banana apple."
    assert count_words(text) == [("apple", 3), ("banana", 2), ("cherry", 1)]


def test_count_words_ties_break_alphabetically() -> None:
    text = "pear apple mango apple mango pear banana"
    assert count_words(text) == [
        ("apple", 2),
        ("mango", 2),
        ("pear", 2),
        ("banana", 1),
    ]


def test_count_words_tie_break_ignores_first_seen_order() -> None:
    assert count_words("zeta alpha") == [("alpha", 1), ("zeta", 1)]


def test_count_words_lowercases_by_default() -> None:
    assert count_words("Hello HELLO hello") == [("hello", 3)]


def test_count_words_ignore_case_false_preserves_case() -> None:
    assert count_words("Apple apple APPLE", ignore_case=False) == [
        ("APPLE", 1),
        ("Apple", 1),
        ("apple", 1),
    ]


def test_count_words_ignore_case_false_counts_case_variants_separately() -> None:
    assert count_words("Apple apple Apple", ignore_case=False) == [
        ("Apple", 2),
        ("apple", 1),
    ]


def test_count_words_token_pattern_splits_on_non_ascii_and_punctuation() -> None:
    # Only [A-Za-z0-9]+ runs are tokens: the apostrophe and the accented
    # letter both act as separators.
    assert count_words("don't café 42") == [
        ("42", 1),
        ("caf", 1),
        ("don", 1),
        ("t", 1),
    ]


def test_count_words_empty_text_returns_empty_list() -> None:
    assert count_words("") == []


def test_count_words_min_len_filters_short_words() -> None:
    assert count_words("a bb ccc bb ccc ccc", min_len=2) == [
        ("ccc", 3),
        ("bb", 2),
    ]


def test_count_words_top_limits_rows_after_sorting() -> None:
    assert count_words("a a b b c", top=2) == [("a", 2), ("b", 2)]


def test_count_words_top_zero_returns_no_rows() -> None:
    assert count_words("a b", top=0) == []


@pytest.mark.parametrize("min_len", [0, -1])
def test_count_words_rejects_min_len_below_one(min_len: int) -> None:
    with pytest.raises(ValueError, match="min_len must be >= 1"):
        count_words("a b", min_len=min_len)


def test_count_words_rejects_negative_top() -> None:
    with pytest.raises(ValueError, match="top must be >= 0"):
        count_words("a b", top=-1)


# --- format_table ----------------------------------------------------------


def test_format_table_tsv() -> None:
    assert format_table([("apple", 3), ("banana", 2)]) == "apple\t3\nbanana\t2"


def test_format_table_single_row_has_no_trailing_newline() -> None:
    assert format_table([("a", 1)]) == "a\t1"


def test_format_table_empty_input_returns_empty_string() -> None:
    assert format_table([]) == ""


# --- main: stdin and file input -------------------------------------------


def test_cli_reads_stdin_by_default(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("b a b\n"))
    rc = main([])
    assert rc == 0
    assert capsys.readouterr().out == "b\t2\na\t1\n"


def test_cli_dash_path_reads_stdin(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("b a b\n"))
    rc = main(["-"])
    assert rc == 0
    assert capsys.readouterr().out == "b\t2\na\t1\n"


def test_cli_empty_stdin_writes_nothing(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    rc = main([])
    assert rc == 0
    assert capsys.readouterr().out == ""


def test_cli_top_and_min_len(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sample = _write_sample(tmp_path, "to be or not to be that is the question")
    rc = main([str(sample), "--min-len", "3", "--top", "2"])
    assert rc == 0
    out = capsys.readouterr().out
    assert out.strip().splitlines() == ["not\t1", "question\t1"]


def test_cli_tie_breaking_orders_equal_counts_alphabetically(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sample = _write_sample(tmp_path, "zebra yak yak zebra ant")
    rc = main([str(sample)])
    assert rc == 0
    assert capsys.readouterr().out == "yak\t2\nzebra\t2\nant\t1\n"


def test_cli_default_is_case_insensitive(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sample = _write_sample(tmp_path, "Apple apple")
    rc = main([str(sample)])
    assert rc == 0
    assert capsys.readouterr().out == "apple\t2\n"


def test_cli_case_sensitive_keeps_case_variants_apart(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sample = _write_sample(tmp_path, "Apple apple")
    rc = main([str(sample), "--case-sensitive"])
    assert rc == 0
    assert capsys.readouterr().out == "Apple\t1\napple\t1\n"


def test_cli_case_sensitive_reads_stdin(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("Go go GO"))
    rc = main(["--case-sensitive"])
    assert rc == 0
    assert capsys.readouterr().out == "GO\t1\nGo\t1\ngo\t1\n"


# --- main: trailing newlines and empty output -----------------------------


def test_cli_tsv_output_ends_with_exactly_one_newline(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sample = _write_sample(tmp_path, "one two two")
    rc = main([str(sample)])
    assert rc == 0
    out = capsys.readouterr().out
    assert out == "two\t2\none\t1\n"
    assert out.endswith("\n")
    assert not out.endswith("\n\n")


def test_cli_empty_tsv_output_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sample = _write_sample(tmp_path, "!!! --- ...")
    rc = main([str(sample)])
    assert rc == 0
    assert capsys.readouterr().out == ""


def test_cli_top_zero_succeeds_with_no_rows(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sample = _write_sample(tmp_path, "a b c")
    rc = main([str(sample), "--top", "0"])
    assert rc == 0
    assert capsys.readouterr().out == ""


def test_cli_json_output_is_array_with_trailing_newline(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sample = _write_sample(tmp_path, "one two two")
    rc = main([str(sample), "--json"])
    assert rc == 0
    out = capsys.readouterr().out
    assert out.endswith("\n")
    assert not out.endswith("\n\n")
    assert json.loads(out) == [
        {"word": "two", "count": 2},
        {"word": "one", "count": 1},
    ]


def test_cli_json_empty_result_is_empty_array(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sample = _write_sample(tmp_path, "!!!")
    rc = main([str(sample), "--json"])
    assert rc == 0
    assert capsys.readouterr().out == "[]\n"


def test_cli_json_respects_top_and_case_sensitive(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sample = _write_sample(tmp_path, "Apple apple apple")
    rc = main([str(sample), "--json", "--top", "1", "--case-sensitive"])
    assert rc == 0
    assert json.loads(capsys.readouterr().out) == [{"word": "apple", "count": 2}]


# --- main: argument validation and missing files --------------------------


@pytest.mark.parametrize(
    "extra_args",
    [
        ["--min-len", "0"],
        ["--min-len", "-2"],
        ["--top", "-1"],
        ["--top", "abc"],
        ["--min-len", "abc"],
        ["--no-such-flag"],
    ],
)
def test_cli_invalid_arguments_exit_2_with_stderr(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    extra_args: list[str],
) -> None:
    sample = _write_sample(tmp_path, "a b")
    rc = main([str(sample), *extra_args])
    captured = capsys.readouterr()
    assert rc == 2
    assert captured.err != ""
    assert captured.out == ""


def test_cli_missing_file_exits_2_with_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    rc = main([str(missing)])
    captured = capsys.readouterr()
    assert rc == 2
    assert captured.err != ""
    assert "missing.txt" in captured.err
    assert captured.out == ""


# --- python -m wordfreq ---------------------------------------------------


def _run_module(
    args: list[str], stdin: str = ""
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "wordfreq", *args],
        input=stdin,
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        check=False,
        timeout=SUBPROCESS_TIMEOUT,
    )


def test_python_m_wordfreq_reads_stdin_by_default() -> None:
    result = _run_module([], stdin="b a b\n")
    assert result.returncode == 0
    assert result.stdout == "b\t2\na\t1\n"
    assert result.stderr == ""


def test_python_m_wordfreq_json_output() -> None:
    result = _run_module(["--json"], stdin="b a b\n")
    assert result.returncode == 0
    assert result.stdout.endswith("\n")
    assert json.loads(result.stdout) == [
        {"word": "b", "count": 2},
        {"word": "a", "count": 1},
    ]


def test_python_m_wordfreq_empty_tsv_writes_nothing() -> None:
    result = _run_module([], stdin="!!!")
    assert result.returncode == 0
    assert result.stdout == ""


def test_python_m_wordfreq_missing_file_exits_2(tmp_path: Path) -> None:
    missing = tmp_path / "missing.txt"
    result = _run_module([str(missing)])
    assert result.returncode == 2
    assert result.stderr != ""
    assert result.stdout == ""


def test_python_m_wordfreq_invalid_argument_exits_2() -> None:
    result = _run_module(["--top", "-1"], stdin="a b")
    assert result.returncode == 2
    assert result.stderr != ""
