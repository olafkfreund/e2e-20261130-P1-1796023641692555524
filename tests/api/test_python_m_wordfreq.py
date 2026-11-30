# Criterion (AC#3): main and python -m wordfreq read from stdin by default and
# return 0 or 2. Verify `python -m wordfreq` run as a subprocess reads stdin and
# prints the frequency table with exit 0, and exits 2 for a missing file.
#
# Target: wordfreq/cli.py::main (invoked via `python -m wordfreq`).

import subprocess
import sys

import pytest

from wordfreq.cli import main  # noqa: F401  (target import; asserts module is importable)


SAMPLE_TEXT = "the cat and the dog and the bird\n"


def _run_wordfreq(args, stdin_text=None, cwd=None):
    return subprocess.run(
        [sys.executable, "-m", "wordfreq", *args],
        input=stdin_text,
        capture_output=True,
        text=True,
        timeout=60,
        cwd=cwd,
    )


def test_python_m_wordfreq_stdin_default_exit_code_zero(tmp_path):
    result = _run_wordfreq([], stdin_text=SAMPLE_TEXT, cwd=tmp_path)
    assert result.returncode == 0


def test_python_m_wordfreq_stdin_default_prints_frequency_table(tmp_path):
    result = _run_wordfreq([], stdin_text=SAMPLE_TEXT, cwd=tmp_path)
    assert "the" in result.stdout


def test_python_m_wordfreq_stdin_default_table_includes_other_words(tmp_path):
    result = _run_wordfreq([], stdin_text=SAMPLE_TEXT, cwd=tmp_path)
    assert all(word in result.stdout for word in ("cat", "dog", "bird"))


def test_python_m_wordfreq_missing_file_exit_code_two(tmp_path):
    missing = tmp_path / "does_not_exist.txt"
    result = _run_wordfreq([str(missing)], cwd=tmp_path)
    assert result.returncode == 2
