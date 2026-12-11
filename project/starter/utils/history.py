"""Remember how often each card was missed, from one session to the next."""

import json
import os
import tempfile
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from utils.quiz_engine import AnswerRecord


class HistoryError(Exception):
    """Progress could not be loaded or saved. The message tells the user why."""


@dataclass(frozen=True)
class CardProgress:
    """How often a card has been asked, and how often it was missed."""

    attempts: int = 0
    misses: int = 0

    @property
    def miss_rate(self) -> float:
        """The share of answers that were wrong, from 0 to 1."""
        return self.misses / self.attempts if self.attempts else 0.0


class ProgressHistory:
    """The progress made on every deck. A deck is known by its full path."""

    def __init__(self) -> None:
        """Start with no progress."""
        self._decks: dict[str, dict[str, CardProgress]] = {}

    @classmethod
    def load(cls, path: Path) -> "ProgressHistory":
        """Return the progress saved in a file, or none if there is no file.

        Raises:
            HistoryError: If the file cannot be read or is damaged.
        """
        history = cls()
        try:
            history._decks = _to_decks(json.loads(path.read_text(encoding="utf-8")))
        except FileNotFoundError:
            pass
        except OSError as error:
            raise HistoryError(
                f"Progress could not be read from {path}: {error.strerror}"
            ) from error
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError) as e:
            raise HistoryError(f"The progress file is damaged: {path}") from e
        return history

    def save(self, path: Path) -> None:
        """Save the progress to a file, replacing it only when fully written.

        Raises:
            HistoryError: If the file cannot be written.
        """
        decks = {
            deck: {front: asdict(progress) for front, progress in cards.items()}
            for deck, cards in self._decks.items()
        }
        unfinished: Path | None = None
        try:
            # A new file in the same folder can be renamed over the old one in a
            # single step, so there is never a half-written file under that name.
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", dir=path.parent, delete=False
            ) as file:
                unfinished = Path(file.name)
                json.dump({"decks": decks}, file, indent=2)
            os.replace(unfinished, path)
            unfinished = None
        except OSError as error:
            raise HistoryError(
                f"Progress could not be saved to {path}: {error.strerror}"
            ) from error
        finally:
            if unfinished is not None:
                unfinished.unlink(missing_ok=True)

    def record(self, deck: Path, records: Iterable[AnswerRecord]) -> None:
        """Add the answers from a session to the progress on a deck."""
        cards = self._decks.setdefault(_key(deck), {})
        for record in records:
            before = cards.get(record.card.front, CardProgress())
            cards[record.card.front] = CardProgress(
                attempts=before.attempts + 1,
                misses=before.misses + (0 if record.correct else 1),
            )

    def progress(self, deck: Path) -> dict[str, CardProgress]:
        """Return the progress on each card in a deck, by the front of the card."""
        return dict(self._decks.get(_key(deck), {}))

    def miss_rates(self, deck: Path) -> dict[str, float]:
        """Return the miss rate of each card in a deck, by the front of the card."""
        return {front: card.miss_rate for front, card in self.progress(deck).items()}


def _key(deck: Path) -> str:
    """Return the name a deck is saved under."""
    return str(deck.resolve())


def _to_decks(data: Any) -> dict[str, dict[str, CardProgress]]:
    """Return the decks held in saved data. Damaged data raises a built-in error."""
    return {
        deck: {front: _to_progress(card) for front, card in cards.items()}
        for deck, cards in data["decks"].items()
    }


def _to_progress(card: Any) -> CardProgress:
    """Return the progress on one card, after checking that its counts make sense."""
    attempts, misses = card["attempts"], card["misses"]
    # Not isinstance(), because Python counts True and False as whole numbers.
    if type(attempts) is not int or type(misses) is not int:
        raise TypeError("a count is not a whole number")
    if attempts < 1 or not 0 <= misses <= attempts:
        raise ValueError("a count is impossible")
    return CardProgress(attempts, misses)
