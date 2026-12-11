"""Whole sessions, run as the user would run them."""

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

PROJECT = Path(__file__).resolve().parent.parent
CARDS = [
    {"front": "DNS", "back": "Domain Name System"},
    {"front": "SSH", "back": "Secure Shell"},
    {"front": "VPN", "back": "Virtual Private Network"},
]


@pytest.fixture
def deck(tmp_path: Path) -> Path:
    """Return a deck of three cards."""
    path = tmp_path / "deck.json"
    path.write_text(json.dumps(CARDS), encoding="utf-8")
    return path


def run(deck: Path, *flags: str, **options: Any) -> "subprocess.CompletedProcess[Any]":
    """Run the program on a deck and wait for it to finish."""
    files = ["-f", str(deck), "--history", str(deck.parent / "progress.json")]
    return subprocess.run(
        [sys.executable, str(PROJECT / "main.py"), *files, *flags],
        capture_output=True,
        timeout=30,
        **options,
    )


def play(
    deck: Path, answers: list[str], *flags: str
) -> "subprocess.CompletedProcess[str]":
    """Run the program, typing one answer to a line."""
    typed = "".join(f"{answer}\n" for answer in answers)
    return run(deck, *flags, input=typed, text=True)


def test_full_session(deck: Path) -> None:
    """Two of three answers are right, and the final statistics say so."""
    result = play(deck, ["domain name system", "no idea", "VIRTUAL PRIVATE NETWORK"])

    assert result.returncode == 0
    assert result.stderr == ""
    assert result.stdout.endswith(
        "\n"
        "Session summary\n"
        "+-----------------+-------+\n"
        "| Total questions |     3 |\n"
        "| Correct         |     2 |\n"
        "| Accuracy        | 66.7% |\n"
        "+-----------------+-------+\n"
        "Terms missed:\n"
        "  SSH: Secure Shell\n"
    )


def test_adaptive_session_asks_a_missed_card_again(deck: Path) -> None:
    result = play(
        deck,
        ["wrong", "secure shell", "virtual private network", "domain name system"],
        "--mode",
        "adaptive",
    )

    assert "4. DNS" in result.stdout
    assert "| Total questions |     4 |" in result.stdout
    assert "| Accuracy        | 75.0% |" in result.stdout


def test_second_session_learns_from_the_first(deck: Path) -> None:
    play(deck, ["domain name system", "secure shell", "wrong"])

    result = play(deck, ["exit"], "--mode", "adaptive")

    assert "1. VPN" in result.stdout


def test_input_that_ends_early_is_not_an_error(deck: Path) -> None:
    result = play(deck, ["domain name system"])

    assert result.returncode == 0
    assert result.stderr == ""
    assert "| Total questions |      1 |" in result.stdout


def test_malformed_deck_shows_no_traceback(deck: Path) -> None:
    deck.write_text('[{"front": "DNS", ', encoding="utf-8")

    result = play(deck, [])

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.startswith("Error: ")
    assert result.stderr.count("\n") == 1


@pytest.mark.parametrize(
    "name", ["glossary.json", "python_basics.json", "server_acronyms.json"]
)
def test_sample_deck_accepts_its_own_answers(tmp_path: Path, name: str) -> None:
    deck = tmp_path / name
    deck.write_bytes((PROJECT / "data" / name).read_bytes())
    data = json.loads(deck.read_text(encoding="utf-8"))
    cards = data["cards"] if isinstance(data, dict) else data

    result = play(deck, [card["back"] for card in cards])

    assert result.stdout.count("Correct!") == len(cards)
    assert "| 100.0% |" in result.stdout


# Unusual consoles


def environment(encoding: str) -> dict[str, str]:
    """Return the environment variables for a console that uses an encoding."""
    return {**os.environ, "PYTHONIOENCODING": encoding}


def test_a_character_the_console_cannot_show_is_replaced(deck: Path) -> None:
    deck.write_text('[{"front": "caf\\u00e9", "back": "shop"}]', encoding="utf-8")

    result = run(deck, input=b"shop\n", env=environment("ascii"))

    assert result.returncode == 0
    assert result.stderr == b""
    assert b"1. caf?" in result.stdout
    assert b"Correct!" in result.stdout


def test_typing_something_that_is_not_text_is_a_wrong_answer(deck: Path) -> None:
    result = run(deck, input=b"\xff\xfe\nexit\n", env=environment("utf-8"))

    assert result.returncode == 0
    assert result.stderr == b""
    assert b"Incorrect." in result.stdout


def test_output_that_nobody_reads_is_not_an_error(deck: Path) -> None:
    """This happens when the output is sent to a program that stops early."""
    files = ["-f", str(deck), "--history", str(deck.parent / "progress.json")]
    with subprocess.Popen(
        [sys.executable, str(PROJECT / "main.py"), *files],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ) as process:
        assert process.stdin and process.stdout and process.stderr
        process.stdout.close()
        process.stdin.close()
        assert process.stderr.read() == b""
    assert process.returncode == 0


@pytest.mark.skipif(not Path("/dev/full").exists(), reason="only Linux has /dev/full")
def test_output_to_a_full_disk_is_one_line_and_exit_code_1(deck: Path) -> None:
    files = ["-f", str(deck), "--history", str(deck.parent / "progress.json")]
    with open("/dev/full", "w", encoding="utf-8") as full:
        result = subprocess.run(
            [sys.executable, str(PROJECT / "main.py"), *files],
            stdin=subprocess.DEVNULL,
            stdout=full,
            stderr=subprocess.PIPE,
            timeout=30,
        )

    assert result.returncode == 1
    assert result.stderr == b"Error: Cannot write the output: No space left on device\n"
