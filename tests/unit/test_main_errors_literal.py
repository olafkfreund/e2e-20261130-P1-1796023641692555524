# Criterion (AC#3): the CLI error path returns exit code 2 with non-empty stderr
# on invalid arguments or missing files; --top 0 succeeds with exit code 0 and
# produces no stdout rows.
#
# Exercises wordfreq.cli._error through wordfreq.cli.main.

import pytest

from wordfreq.cli import main


@pytest.fixture
def sample_text_file(tmp_path):
    path = tmp_path / "sample.txt"
    path.write_text("the quick brown fox jumps over the lazy dog the end\n", encoding="utf-8")
    return path


@pytest.mark.parametrize(
    "build_argv",
    [
        pytest.param(
            lambda f: ["--top=-1", str(f)],
            id="negative_top",
        ),
        pytest.param(
            lambda f: ["--min-len", "0", str(f)],
            id="min_len_zero",
        ),
        pytest.param(
            lambda f: ["--no-such-flag", str(f)],
            id="unknown_flag",
        ),
        pytest.param(
            lambda f: ["--top", "5", str(f.parent / "does_not_exist.txt")],
            id="missing_file",
        ),
    ],
)
def test_main_invalid_arguments_returns_two_with_stderr(
    build_argv, sample_text_file, capsys
):
    exit_code = main(build_argv(sample_text_file))

    captured = capsys.readouterr()
    assert exit_code == 2
    assert captured.err.strip() != ""


def test_main_top_zero_returns_zero_with_no_stdout_rows(sample_text_file, capsys):
    exit_code = main(["--top", "0", str(sample_text_file)])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out.strip() == ""
