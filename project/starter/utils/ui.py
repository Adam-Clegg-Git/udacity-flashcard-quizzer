"""Everything the user sees on the screen and types at the keyboard."""

import sys
from collections.abc import Callable, Collection, Mapping, Sequence
from pathlib import Path
from typing import TextIO

from utils.history import CardProgress
from utils.models import Flashcard
from utils.quiz_engine import SessionStats

EXIT_WORD = "exit"
MOST_HARD_CARDS = 5

_GREEN = "\x1b[32m"
_RED = "\x1b[31m"
_RESET = "\x1b[0m"


def supports_color(stream: TextIO, environment: Mapping[str, str]) -> bool:
    """Return whether to use colour, which is only for a terminal that wants it.

    Setting the NO_COLOR variable turns colour off (see https://no-color.org).
    """
    return (
        stream.isatty()
        and not environment.get("NO_COLOR")
        and environment.get("TERM") != "dumb"
    )


class ConsoleUI:
    """Talks to the user. Tests can replace both the keyboard and the screen."""

    def __init__(
        self,
        read: Callable[[str], str] = input,
        output: TextIO | None = None,
        color: bool = False,
    ) -> None:
        """Choose how to talk to the user.

        Args:
            read: Shows the prompt it is given and returns what the user types.
            output: Where to print. The default is standard output.
            color: Whether to use colour.
        """
        self._read = read
        self._output = output or sys.stdout
        self._color = color

    def welcome(self, card_count: int, mode: str) -> None:
        """Say what is about to happen and how to stop it."""
        cards = "card" if card_count == 1 else "cards"
        self._print(f"Flashcard Quizzer: {card_count} {cards}, {mode} mode.")
        self._print(f'Type "{EXIT_WORD}" or press Ctrl+C to stop.')

    def nothing_to_review(self) -> None:
        """Say that there is no quiz because no card has been missed."""
        self._print("Nothing to review: no missed cards in this deck yet.")

    def ask(self, card: Flashcard, number: int) -> str | None:
        """Ask a question and return the answer, or None if the user is leaving."""
        self._print(f"\n{number}. {card.front}")
        try:
            answer = self._read("Your answer: ")
        except EOFError:
            self.new_line()
            return None
        return None if answer.strip().lower() == EXIT_WORD else answer

    def feedback(self, card: Flashcard, correct: bool, exact: bool = True) -> None:
        """Say whether an answer was right, and give the answer if it was not exact."""
        if correct:
            ending = "" if exact else f" The exact answer is: {card.back}"
            self._print(self._paint("Correct!", _GREEN) + ending)
        else:
            self._print(f"{self._paint('Incorrect.', _RED)} The answer is: {card.back}")

    def new_line(self) -> None:
        """Move past a line that the user left unfinished."""
        self._print()

    def summary(self, stats: SessionStats) -> None:
        """Show the score for a quiz and the terms that were missed."""
        self._print("\nSession summary")
        self._table(
            [
                ("Total questions", str(stats.total)),
                ("Correct", str(stats.correct)),
                ("Accuracy", f"{stats.accuracy:.1f}%"),
            ]
        )
        if not stats.missed:
            self._print("Terms missed: none")
            return
        self._print("Terms missed:")
        for card in stats.missed:
            self._print(f"  {_one_line(card.front)}: {_one_line(card.back)}")

    def exported(self, path: Path) -> None:
        """Say where the results were saved."""
        self._print(f"Results saved to {path}")

    def progress_report(
        self, cards: Sequence[Flashcard], progress: Mapping[str, CardProgress]
    ) -> None:
        """Show the progress saved for a deck, apart from cards no longer in it."""
        fronts = dict.fromkeys(card.front for card in cards)
        asked = {front: progress[front] for front in fronts if front in progress}
        if not asked:
            self._print("No saved progress for this deck yet.")
            return
        self._progress_totals(asked.values(), len(fronts))
        self._hardest_cards(asked)

    def _progress_totals(self, asked: Collection[CardProgress], in_deck: int) -> None:
        """Show the totals for the cards that have been asked."""
        attempts = sum(card.attempts for card in asked)
        misses = sum(card.misses for card in asked)
        self._print("Saved progress")
        self._table(
            [
                ("Cards practised", f"{len(asked)} of {in_deck}"),
                ("Answers given", str(attempts)),
                ("Accuracy", f"{100 * (attempts - misses) / attempts:.1f}%"),
            ]
        )

    def _hardest_cards(self, asked: Mapping[str, CardProgress]) -> None:
        """List the cards missed most often, if any were missed."""
        missed = [(front, card) for front, card in asked.items() if card.misses]
        missed.sort(key=lambda item: item[1].miss_rate, reverse=True)
        if missed:
            self._print("Hardest cards:")
        for front, card in missed[:MOST_HARD_CARDS]:
            self._print(
                f"  {_one_line(front)}: missed {card.misses} of {card.attempts}"
            )

    def _table(self, rows: Sequence[tuple[str, str]]) -> None:
        """Print a table of names and values."""
        names = max(len(name) for name, _ in rows)
        values = max(len(value) for _, value in rows)
        border = f"+{'-' * (names + 2)}+{'-' * (values + 2)}+"
        self._print(border)
        for name, value in rows:
            self._print(f"| {name:<{names}} | {value:>{values}} |")
        self._print(border)

    def _paint(self, text: str, color: str) -> str:
        """Return the text in a colour, if colour is in use."""
        return f"{color}{text}{_RESET}" if self._color else text

    def _print(self, text: str = "") -> None:
        """Print a line."""
        print(text, file=self._output)


def _one_line(text: str) -> str:
    """Return text with its line breaks turned into spaces."""
    return " ".join(text.split())
