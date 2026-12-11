"""Tests for what is shown on the screen."""

import io

import pytest

from utils.history import CardProgress
from utils.models import Flashcard
from utils.quiz_engine import SessionStats
from utils.ui import ConsoleUI, supports_color

DNS = Flashcard("DNS", "Domain Name System")
SSH = Flashcard("SSH", "Secure Shell")
GREEN, RED, RESET = "\x1b[32m", "\x1b[31m", "\x1b[0m"


class Terminal(io.StringIO):
    """Output that claims to be a real terminal."""

    def isatty(self) -> bool:
        """Return that it is one."""
        return True


@pytest.fixture
def screen() -> io.StringIO:
    """Return somewhere to print."""
    return io.StringIO()


@pytest.fixture
def ui(screen: io.StringIO) -> ConsoleUI:
    """Return a user interface without colour, where the user types "domain"."""
    return ConsoleUI(lambda prompt: "domain", screen)


# Starting


@pytest.mark.parametrize(("count", "cards"), [(1, "1 card"), (2, "2 cards")])
def test_welcome_gives_the_mode_and_how_to_stop(
    ui: ConsoleUI, screen: io.StringIO, count: int, cards: str
) -> None:
    ui.welcome(count, "adaptive")

    assert screen.getvalue() == (
        f"Flashcard Quizzer: {cards}, adaptive mode.\n"
        'Type "exit" or press Ctrl+C to stop.\n'
    )


# Asking


def test_ask_shows_the_front_but_not_the_back(
    ui: ConsoleUI, screen: io.StringIO
) -> None:
    ui.ask(DNS, 3)

    assert screen.getvalue() == "\n3. DNS\n"


def test_ask_returns_what_the_user_types(ui: ConsoleUI) -> None:
    assert ui.ask(DNS, 1) == "domain"


@pytest.mark.parametrize("typed", ["exit", "EXIT", "  Exit "])
def test_ask_returns_none_for_the_word_exit(screen: io.StringIO, typed: str) -> None:
    assert ConsoleUI(lambda prompt: typed, screen).ask(DNS, 1) is None


def test_ask_accepts_an_answer_that_only_contains_the_word_exit(
    screen: io.StringIO,
) -> None:
    assert ConsoleUI(lambda prompt: "exit code", screen).ask(DNS, 1) == "exit code"


def test_ask_returns_none_when_there_is_no_more_input(screen: io.StringIO) -> None:
    def end(prompt: str) -> str:
        raise EOFError

    assert ConsoleUI(end, screen).ask(DNS, 1) is None
    assert screen.getvalue() == "\n1. DNS\n\n"


# Feedback


def test_feedback_for_a_correct_answer_is_green(screen: io.StringIO) -> None:
    ConsoleUI(input, screen, color=True).feedback(DNS, correct=True)

    assert screen.getvalue() == f"{GREEN}Correct!{RESET}\n"


def test_feedback_for_a_wrong_answer_is_red_and_shows_the_answer(
    screen: io.StringIO,
) -> None:
    ConsoleUI(input, screen, color=True).feedback(DNS, correct=False)

    assert screen.getvalue() == (
        f"{RED}Incorrect.{RESET} The answer is: Domain Name System\n"
    )


def test_feedback_is_plain_text_without_color(
    ui: ConsoleUI, screen: io.StringIO
) -> None:
    ui.feedback(DNS, correct=True)
    ui.feedback(DNS, correct=False)

    assert screen.getvalue() == (
        "Correct!\nIncorrect. The answer is: Domain Name System\n"
    )


def test_feedback_for_a_typo_is_green_and_shows_the_exact_answer(
    screen: io.StringIO,
) -> None:
    ConsoleUI(input, screen, color=True).feedback(DNS, correct=True, exact=False)

    assert screen.getvalue() == (
        f"{GREEN}Correct!{RESET} The exact answer is: Domain Name System\n"
    )


@pytest.mark.parametrize(
    ("stream", "environment", "expected"),
    [
        (Terminal(), {}, True),
        (Terminal(), {"NO_COLOR": ""}, True),
        (Terminal(), {"NO_COLOR": "1"}, False),
        (Terminal(), {"TERM": "dumb"}, False),
        (io.StringIO(), {}, False),
    ],
    ids=["terminal", "NO_COLOR empty", "NO_COLOR set", "dumb terminal", "file"],
)
def test_color_is_only_for_a_terminal_that_wants_it(
    stream: io.StringIO, environment: dict[str, str], expected: bool
) -> None:
    assert supports_color(stream, environment) is expected


# The summary


def test_summary_is_laid_out_as_a_table(ui: ConsoleUI, screen: io.StringIO) -> None:
    ui.summary(SessionStats(total=3, correct=1, missed=[SSH, DNS]))

    assert screen.getvalue() == (
        "\n"
        "Session summary\n"
        "+-----------------+-------+\n"
        "| Total questions |     3 |\n"
        "| Correct         |     1 |\n"
        "| Accuracy        | 33.3% |\n"
        "+-----------------+-------+\n"
        "Terms missed:\n"
        "  SSH: Secure Shell\n"
        "  DNS: Domain Name System\n"
    )


def test_summary_says_when_nothing_was_missed(
    ui: ConsoleUI, screen: io.StringIO
) -> None:
    ui.summary(SessionStats(total=2, correct=2, missed=[]))

    assert screen.getvalue() == (
        "\n"
        "Session summary\n"
        "+-----------------+--------+\n"
        "| Total questions |      2 |\n"
        "| Correct         |      2 |\n"
        "| Accuracy        | 100.0% |\n"
        "+-----------------+--------+\n"
        "Terms missed: none\n"
    )


def test_summary_keeps_each_missed_term_on_one_line(
    ui: ConsoleUI, screen: io.StringIO
) -> None:
    card = Flashcard("What is\n  DNS?", "Domain\nName System")

    ui.summary(SessionStats(total=1, correct=0, missed=[card]))

    assert screen.getvalue().endswith("\n  What is DNS?: Domain Name System\n")


# The progress report


def test_progress_report_shows_totals_and_hardest_cards_first(
    ui: ConsoleUI, screen: io.StringIO
) -> None:
    ui.progress_report(
        [DNS, SSH, Flashcard("IP", "Internet Protocol")],
        {"DNS": CardProgress(4, 1), "SSH": CardProgress(6, 3)},
    )

    assert screen.getvalue() == (
        "Saved progress\n"
        "+-----------------+--------+\n"
        "| Cards practised | 2 of 3 |\n"
        "| Answers given   |     10 |\n"
        "| Accuracy        |  60.0% |\n"
        "+-----------------+--------+\n"
        "Hardest cards:\n"
        "  SSH: missed 3 of 6\n"
        "  DNS: missed 1 of 4\n"
    )


def test_progress_report_has_no_hardest_cards_if_none_were_missed(
    ui: ConsoleUI, screen: io.StringIO
) -> None:
    ui.progress_report([DNS], {"DNS": CardProgress(2, 0)})

    assert screen.getvalue().endswith("| 100.0% |\n+-----------------+--------+\n")


def test_progress_report_lists_at_most_five_hardest_cards(
    ui: ConsoleUI, screen: io.StringIO
) -> None:
    cards = [Flashcard(f"card {number}", "back") for number in range(1, 8)]

    ui.progress_report(
        cards, {card.front: CardProgress(9, n) for n, card in enumerate(cards, 1)}
    )

    lines = screen.getvalue().splitlines()
    listed = lines[lines.index("Hardest cards:") + 1 :]
    assert [line.split(":")[0].strip() for line in listed] == [
        "card 7",
        "card 6",
        "card 5",
        "card 4",
        "card 3",
    ]


def test_progress_report_leaves_out_cards_no_longer_in_the_deck(
    ui: ConsoleUI, screen: io.StringIO
) -> None:
    ui.progress_report([DNS], {"DNS": CardProgress(1, 0), "OLD": CardProgress(5, 5)})

    assert "| Cards practised | 1 of 1 |" in screen.getvalue()
    assert "OLD" not in screen.getvalue()


@pytest.mark.parametrize("progress", [{}, {"OLD": CardProgress(5, 5)}])
def test_progress_report_says_when_there_is_none(
    ui: ConsoleUI, screen: io.StringIO, progress: dict[str, CardProgress]
) -> None:
    ui.progress_report([DNS], progress)

    assert screen.getvalue() == "No saved progress for this deck yet.\n"
