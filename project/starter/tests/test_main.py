"""Tests for the command line: its flags, messages and exit codes."""

import io
import json
import os
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

import main as app
from utils.exporter import ExportError

Typed = str | type[BaseException]
Capture = pytest.CaptureFixture[str]


@pytest.fixture
def deck(tmp_path: Path) -> Path:
    """Return a deck of two cards, A and B, with the answers one and two."""
    path = tmp_path / "deck.json"
    cards = [{"front": "A", "back": "one"}, {"front": "B", "back": "two"}]
    path.write_text(json.dumps(cards), encoding="utf-8")
    return path


@pytest.fixture
def progress(tmp_path: Path) -> Path:
    """Return where progress is saved. The file does not exist yet."""
    return tmp_path / "progress.json"


@pytest.fixture
def run(
    deck: Path, progress: Path, monkeypatch: pytest.MonkeyPatch
) -> Callable[..., int]:
    """Return a function that runs the app on the deck and gives its exit code.

    It takes extra flags, and what the user types. An exception in that list is
    raised, the way Ctrl+C raises KeyboardInterrupt.
    """

    def start(*flags: str, typing: list[Typed] | None = None) -> int:
        keyboard = iter(typing or [])

        def read(prompt: str = "") -> str:
            typed = next(keyboard)
            if isinstance(typed, str):
                return typed
            raise typed

        monkeypatch.setattr("builtins.input", read)
        return app.main(["-f", str(deck), "--history", str(progress), *flags])

    return start


def saved_counts(progress: Path) -> dict[str, tuple[int, int]]:
    """Return the saved attempts and misses for each card in the only deck."""
    (cards,) = json.loads(progress.read_text(encoding="utf-8"))["decks"].values()
    return {front: (card["attempts"], card["misses"]) for front, card in cards.items()}


# Flags


def test_help_lists_every_flag(capsys: Capture) -> None:
    with pytest.raises(SystemExit) as stopped:
        app.main(["--help"])

    shown = capsys.readouterr().out
    assert stopped.value.code == 0
    for flag in (
        "-f",
        "--file",
        "-m",
        "--mode",
        "--allow-typos",
        "--stats",
        "--export",
        "--history",
    ):
        assert flag in shown


@pytest.mark.parametrize("flags", [[], ["-f", "deck.json", "-m", "backwards"]])
def test_wrong_flags_exit_with_code_2(flags: list[str], capsys: Capture) -> None:
    with pytest.raises(SystemExit) as stopped:
        app.main(flags)

    assert stopped.value.code == 2
    assert "usage:" in capsys.readouterr().err


@pytest.mark.parametrize("mode", ["sequential", "random", "adaptive", "Adaptive"])
def test_mode_flag_chooses_the_mode(
    run: Callable[..., int], capsys: Capture, mode: str
) -> None:
    assert run("-m", mode, typing=["exit"]) == 0
    assert f"2 cards, {mode.lower()} mode." in capsys.readouterr().out


def test_mode_is_sequential_unless_chosen(
    run: Callable[..., int], capsys: Capture
) -> None:
    run(typing=["exit"])

    assert "sequential mode" in capsys.readouterr().out


# Playing


@pytest.mark.parametrize("leave", ["exit", KeyboardInterrupt, EOFError])
def test_leaving_early_still_shows_the_summary(
    run: Callable[..., int], capsys: Capture, leave: Typed
) -> None:
    assert run(typing=["wrong", leave]) == 0

    captured = capsys.readouterr()
    assert captured.err == ""
    assert captured.out.startswith(
        "Flashcard Quizzer: 2 cards, sequential mode.\n"
        'Type "exit" or press Ctrl+C to stop.\n'
        "\n1. A\n"
        "Incorrect. The answer is: one\n"
        "\n2. B\n"
    )
    assert captured.out.endswith(
        "\nSession summary\n"
        "+-----------------+------+\n"
        "| Total questions |    1 |\n"
        "| Correct         |    0 |\n"
        "| Accuracy        | 0.0% |\n"
        "+-----------------+------+\n"
        "Terms missed:\n"
        "  A: one\n"
    )


def test_ctrl_c_starts_a_new_line(run: Callable[..., int], capsys: Capture) -> None:
    """Otherwise the summary would follow the ^C that the terminal shows."""
    run(typing=[KeyboardInterrupt])

    assert "1. A\n\n\nSession summary\n" in capsys.readouterr().out


# Files that cannot be used


def test_missing_deck_prints_one_line_and_exits_with_code_1(
    run: Callable[..., int], deck: Path, progress: Path, capsys: Capture
) -> None:
    deck.unlink()

    assert run() == 1

    captured = capsys.readouterr()
    assert captured.err == f"Error: Deck not found: {deck}\n"
    assert captured.out == ""
    assert not progress.exists()


def test_damaged_progress_is_a_warning_and_is_not_overwritten(
    run: Callable[..., int], progress: Path, capsys: Capture
) -> None:
    progress.write_text("damaged", encoding="utf-8")

    assert run(typing=["one", "two"]) == 0

    captured = capsys.readouterr()
    assert captured.err.startswith("Warning: The progress file is damaged")
    assert captured.err.count("\n") == 1
    assert "| 100.0% |" in captured.out
    assert progress.read_text(encoding="utf-8") == "damaged"


def test_progress_that_cannot_be_saved_is_a_warning(
    run: Callable[..., int], tmp_path: Path, capsys: Capture
) -> None:
    nowhere = str(tmp_path / "missing" / "progress.json")

    assert run("--history", nowhere, typing=["one", "two"]) == 0

    captured = capsys.readouterr()
    assert captured.err.startswith("Warning: Progress could not be saved")
    assert captured.err.count("\n") == 1
    assert "Session summary" in captured.out


def test_ctrl_c_before_the_quiz_exits_quietly(
    run: Callable[..., int], monkeypatch: pytest.MonkeyPatch, capsys: Capture
) -> None:
    def interrupt(path: Path) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(app, "load_flashcards", interrupt)

    assert run() == 0
    assert capsys.readouterr().err == ""


# Saved progress


def test_answers_are_saved_for_next_time(
    run: Callable[..., int], progress: Path
) -> None:
    run(typing=["one", "wrong"])
    run(typing=["wrong", "wrong"])

    assert saved_counts(progress) == {"A": (2, 1), "B": (2, 2)}


def test_answers_given_before_ctrl_c_are_saved(
    run: Callable[..., int], progress: Path
) -> None:
    run(typing=["wrong", KeyboardInterrupt])

    assert saved_counts(progress) == {"A": (1, 1)}


def test_nothing_is_saved_if_nothing_was_answered(
    run: Callable[..., int], progress: Path
) -> None:
    run(typing=["exit"])

    assert not progress.exists()


def test_adaptive_mode_starts_with_the_card_missed_last_session(
    run: Callable[..., int], capsys: Capture
) -> None:
    run(typing=["one", "wrong"])
    capsys.readouterr()

    run("-m", "adaptive", typing=["exit"])

    assert "\n1. B\n" in capsys.readouterr().out


# The --stats flag


def test_stats_shows_saved_progress_without_starting_a_quiz(
    run: Callable[..., int], capsys: Capture
) -> None:
    run(typing=["one", "wrong"])
    capsys.readouterr()

    assert run("--stats") == 0

    shown = capsys.readouterr().out
    assert shown.startswith("Saved progress\n")
    assert "|  50.0% |" in shown
    assert shown.endswith("Hardest cards:\n  B: missed 1 of 1\n")


def test_stats_before_any_quiz_says_there_is_no_progress(
    run: Callable[..., int], capsys: Capture
) -> None:
    assert run("--stats") == 0
    assert capsys.readouterr().out == "No saved progress for this deck yet.\n"


def test_stats_with_damaged_progress_exits_with_code_1(
    run: Callable[..., int], progress: Path, capsys: Capture
) -> None:
    progress.write_text("damaged", encoding="utf-8")

    assert run("--stats") == 1
    assert capsys.readouterr().err == (
        f"Error: The progress file is damaged: {progress}\n"
    )


# Closed input and output, which Python sets to None


def test_closed_input_ends_the_quiz(
    deck: Path, progress: Path, monkeypatch: pytest.MonkeyPatch, capsys: Capture
) -> None:
    monkeypatch.setattr("sys.stdin", None)

    assert app.main(["-f", str(deck), "--history", str(progress)]) == 0

    captured = capsys.readouterr()
    sys.stdin.close()
    assert captured.err == ""
    assert "Session summary" in captured.out


def test_closed_output_is_not_an_error(
    run: Callable[..., int], progress: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("sys.stdout", None)

    assert run(typing=["one", "wrong"]) == 0
    sys.stdout.close()
    assert saved_counts(progress) == {"A": (1, 0), "B": (1, 1)}


# Review mode


def test_review_mode_asks_only_the_card_missed_last_session(
    run: Callable[..., int], capsys: Capture
) -> None:
    run(typing=["one", "wrong"])
    capsys.readouterr()

    assert run("-m", "review", typing=["two"]) == 0

    shown = capsys.readouterr().out
    assert shown.startswith("Flashcard Quizzer: 1 card, review mode.\n")
    assert "\n1. B\nCorrect!\n\nSession summary\n" in shown


def test_review_mode_with_nothing_to_review_says_so(
    run: Callable[..., int], progress: Path, capsys: Capture
) -> None:
    run(typing=["one", "two"])
    before = progress.read_text(encoding="utf-8")
    capsys.readouterr()

    assert run("-m", "review") == 0

    captured = capsys.readouterr()
    assert captured.out == "Nothing to review: no missed cards in this deck yet.\n"
    assert captured.err == ""
    assert progress.read_text(encoding="utf-8") == before


# The --allow-typos flag


@pytest.mark.parametrize(
    ("flags", "feedback"),
    [
        ([], "Incorrect. The answer is: Secure Shell\n"),
        (["--allow-typos"], "Correct! The exact answer is: Secure Shell\n"),
    ],
    ids=["without", "with"],
)
def test_a_typo_is_only_accepted_with_the_flag(
    run: Callable[..., int],
    deck: Path,
    capsys: Capture,
    flags: list[str],
    feedback: str,
) -> None:
    deck.write_text('[{"front": "SSH", "back": "Secure Shell"}]', encoding="utf-8")

    assert run(*flags, typing=["secure shel"]) == 0
    assert feedback in capsys.readouterr().out


# The --export flag


@pytest.fixture
def results(tmp_path: Path) -> Path:
    """Return where to export results. The file does not exist yet."""
    return tmp_path / "results.csv"


def test_export_saves_the_results_and_says_so(
    run: Callable[..., int], results: Path, capsys: Capture
) -> None:
    assert run("--export", str(results), typing=["one", "wrong"]) == 0

    assert results.read_text(encoding="utf-8-sig").splitlines() == [
        "Front,Back,Result",
        "A,one,correct",
        "B,two,incorrect",
    ]
    assert capsys.readouterr().out.endswith(f"\nResults saved to {results}\n")


def test_export_saves_the_answers_given_before_ctrl_c(
    run: Callable[..., int], results: Path
) -> None:
    run("--export", str(results), typing=["one", KeyboardInterrupt])

    assert results.read_text(encoding="utf-8-sig").count("\n") == 2


def test_export_does_nothing_if_nothing_was_answered(
    run: Callable[..., int], results: Path, capsys: Capture
) -> None:
    assert run("--export", str(results), typing=["exit"]) == 0
    assert not results.exists()
    assert "saved" not in capsys.readouterr().out


def test_export_over_the_deck_is_refused_before_the_quiz(
    run: Callable[..., int], deck: Path, capsys: Capture
) -> None:
    before = deck.read_text(encoding="utf-8")

    assert run("--export", str(deck)) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("Error: ")
    assert captured.err.count("\n") == 1
    assert deck.read_text(encoding="utf-8") == before


def test_export_to_the_progress_file_is_refused_before_the_quiz(
    run: Callable[..., int], progress: Path, capsys: Capture
) -> None:
    """Saving progress would create the file, and an export never overwrites one."""
    same = progress.parent / ".." / progress.parent.name / progress.name

    assert run("--export", str(same)) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "--export and --history" in captured.err
    assert captured.err.count("\n") == 1


def test_export_that_fails_after_the_quiz_keeps_the_progress_and_summary(
    run: Callable[..., int],
    progress: Path,
    results: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: Capture,
) -> None:
    def fail(*args: object) -> None:
        raise ExportError("no space")

    monkeypatch.setattr(app, "export_results", fail)

    assert run("--export", str(results), typing=["one", "wrong"]) == 1
    captured = capsys.readouterr()
    assert captured.err == "Error: no space\n"
    assert captured.out.endswith("Terms missed:\n  B: two\n")
    assert saved_counts(progress) == {"A": (1, 0), "B": (1, 1)}


def test_export_and_stats_cannot_be_used_together(
    run: Callable[..., int], results: Path
) -> None:
    with pytest.raises(SystemExit) as stopped:
        run("--stats", "--export", str(results))

    assert stopped.value.code == 2


class BrokenScreen(io.StringIO):
    """Output that breaks when the summary is printed, as a closed pipe does."""

    def write(self, text: str) -> int:
        """Accept text until the summary starts."""
        if "Session summary" in text:
            raise BrokenPipeError(32, "Broken pipe")
        return super().write(text)

    def fileno(self) -> int:
        """Return a file that throws its output away."""
        return os.open(os.devnull, os.O_WRONLY)


def test_progress_is_saved_even_if_the_output_breaks_at_the_end(
    run: Callable[..., int], progress: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("sys.stdout", BrokenScreen())

    assert run(typing=["one", "wrong"]) == 0
    assert saved_counts(progress) == {"A": (1, 0), "B": (1, 1)}
