"""The rules of the quiz. Nothing here prints or reads input.

Design patterns:
    Strategy: each ``QuizMode`` is one way of choosing the next card.
    Factory: ``QuizModeFactory`` builds a mode from its name.
"""

import os.path
import random
import unicodedata
from abc import ABC, abstractmethod
from collections import Counter, deque
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from utils.models import Flashcard

# In an answer shorter than this, one wrong letter can make another word.
SHORTEST_WITH_TYPO = 8


class QuizMode(ABC):
    """A way of choosing which card to ask next."""

    def __init__(self, cards: Sequence[Flashcard]) -> None:
        """Get ready to ask the cards, leaving the caller's sequence unchanged.

        Raises:
            ValueError: If there are no cards.
        """
        if not cards:
            raise ValueError("A quiz needs at least one card.")
        self._waiting = deque(cards)

    @property
    def cards_left(self) -> int:
        """How many cards are waiting to be asked."""
        return len(self._waiting)

    @abstractmethod
    def next_card(self) -> Flashcard | None:
        """Return the next card to ask, or None when the quiz is over."""

    def record_result(self, card: Flashcard, correct: bool) -> None:
        """Note how a card was answered. Most modes have no use for it."""

    def _take(self) -> Flashcard | None:
        """Remove and return the first waiting card, or None if there are none."""
        return self._waiting.popleft() if self._waiting else None


class SequentialMode(QuizMode):
    """Ask each card once, in deck order."""

    def next_card(self) -> Flashcard | None:
        """Return the next card in the deck, or None after the last."""
        return self._take()


class RandomMode(QuizMode):
    """Ask each card once, in a random order."""

    def __init__(
        self, cards: Sequence[Flashcard], rng: random.Random | None = None
    ) -> None:
        """Shuffle the cards, in a repeatable order if given a seeded generator."""
        super().__init__(cards)
        (rng or random.Random()).shuffle(self._waiting)

    def next_card(self) -> Flashcard | None:
        """Return the next shuffled card, or None after the last."""
        return self._take()


class AdaptiveMode(QuizMode):
    """Ask the cards the user gets wrong first, and ask them again.

    A missed card returns after ``CARDS_BETWEEN`` others, or sooner if fewer are
    waiting. No card is asked more than ``MAX_TIMES``, so the quiz always ends.
    """

    CARDS_BETWEEN = 2
    MAX_TIMES = 3

    def __init__(
        self,
        cards: Sequence[Flashcard],
        miss_rates: Mapping[str, float] | None = None,
    ) -> None:
        """Put the cards missed most before at the start.

        Args:
            cards: The deck.
            miss_rates: The share of past answers that were wrong, from 0 to 1, by
                the front of the card. A card that is not listed counts as 0.
        """
        super().__init__(_worst_first(cards, miss_rates or {}))
        self._times_asked: Counter[Flashcard] = Counter()

    def next_card(self) -> Flashcard | None:
        """Return the card that most needs practice, or None when all are done."""
        return self._take()

    def record_result(self, card: Flashcard, correct: bool) -> None:
        """Arrange for a missed card to be asked again, up to the limit."""
        self._times_asked[card] += 1
        # A card listed twice in the deck is still waiting to be asked again.
        times = self._times_asked[card] + self._waiting.count(card)
        if not correct and times < self.MAX_TIMES:
            self._waiting.insert(self.CARDS_BETWEEN, card)


class ReviewMode(QuizMode):
    """Ask only the cards missed in earlier sessions, worst first, once each."""

    def __init__(
        self,
        cards: Sequence[Flashcard],
        miss_rates: Mapping[str, float] | None = None,
    ) -> None:
        """Keep only the cards missed before. There may be none.

        Args:
            cards: The deck.
            miss_rates: As for AdaptiveMode.
        """
        super().__init__(cards)
        rates = miss_rates or {}
        missed = [card for card in cards if rates.get(card.front, 0.0) > 0]
        self._waiting = deque(_worst_first(missed, rates))

    def next_card(self) -> Flashcard | None:
        """Return the next card to review, or None after the last."""
        return self._take()


def _worst_first(
    cards: Sequence[Flashcard], miss_rates: Mapping[str, float]
) -> list[Flashcard]:
    """Return the cards with the most missed first, otherwise in deck order."""
    return sorted(cards, key=lambda card: -miss_rates.get(card.front, 0.0))


ModeBuilder = Callable[[Sequence[Flashcard], Mapping[str, float]], QuizMode]


class QuizModeFactory:
    """Build a quiz mode from its name. This is the only list of the modes."""

    _BUILDERS: dict[str, ModeBuilder] = {
        "sequential": lambda cards, miss_rates: SequentialMode(cards),
        "random": lambda cards, miss_rates: RandomMode(cards),
        "adaptive": AdaptiveMode,
        "review": ReviewMode,
    }

    @classmethod
    def names(cls) -> list[str]:
        """Return the name of every mode."""
        return list(cls._BUILDERS)

    @classmethod
    def create(
        cls,
        name: str,
        cards: Sequence[Flashcard],
        miss_rates: Mapping[str, float] | None = None,
    ) -> QuizMode:
        """Return a mode that is ready to ask the cards.

        Raises:
            ValueError: If there is no such mode, or there are no cards.
        """
        builder = cls._BUILDERS.get(name.lower())
        if builder is None:
            raise ValueError(
                f"There is no '{name}' mode. Choose from: {', '.join(cls.names())}."
            )
        return builder(cards, miss_rates or {})


def is_correct(card: Flashcard, answer: str) -> bool:
    """Return whether an answer matches the back of a card.

    Case, spacing and the way accents are stored make no difference.
    """
    return _simplify(answer) == _simplify(card.back)


def is_close(card: Flashcard, answer: str) -> bool:
    """Return whether an answer is right apart from, at most, one typo.

    A typo is a letter that is missing, extra, wrong or swapped with the next. Short
    answers, numbers and the first letter of each word must be exact, because a typo
    in one of those can make a different answer.
    """
    right, given = _simplify(card.back), _simplify(answer)
    if given == right:
        return True
    return (
        len(right) >= SHORTEST_WITH_TYPO
        and _first_letters(given) == _first_letters(right)
        and _digits(given) == _digits(right)
        and _is_one_typo(given, right)
    )


def _first_letters(text: str) -> list[str]:
    """Return the first letter of each word."""
    return [word[0] for word in text.split()]


def _digits(text: str) -> list[str]:
    """Return the digits in text."""
    return [character for character in text if character.isdigit()]


def _is_one_typo(given: str, right: str) -> bool:
    """Return whether two texts that differ are one typo apart."""
    # Remove what they share at the start, then at the end. The typo is left.
    start = len(os.path.commonprefix([given, right]))
    given, right = given[start:][::-1], right[start:][::-1]
    end = len(os.path.commonprefix([given, right]))
    given, right = given[end:], right[end:]
    is_swap = len(given) == 2 and given == right[::-1]
    return is_swap or (len(given) <= 1 and len(right) <= 1)


def _simplify(text: str) -> str:
    """Return text in the form that answers are compared in."""
    return unicodedata.normalize("NFC", " ".join(text.split()).casefold())


@dataclass(frozen=True)
class AnswerRecord:
    """A card that was asked, and whether the answer was right."""

    card: Flashcard
    correct: bool


@dataclass(frozen=True)
class SessionStats:
    """The score for a quiz."""

    total: int
    correct: int
    missed: list[Flashcard]

    @property
    def accuracy(self) -> float:
        """The percentage of answers that were right, or 0 if there were none."""
        return 100 * self.correct / self.total if self.total else 0.0


class QuizSession:
    """One quiz: gets cards from a mode, checks the answers and keeps score."""

    def __init__(self, mode: QuizMode, allow_typos: bool = False) -> None:
        """Start a quiz.

        Args:
            mode: Chooses the cards to ask.
            allow_typos: Whether an answer with one typo is right.
        """
        self._mode = mode
        self._is_right = is_close if allow_typos else is_correct
        self._question: Flashcard | None = None
        self.records: list[AnswerRecord] = []

    def next_card(self) -> Flashcard | None:
        """Move on to the next card and return it, or None when the quiz is over."""
        self._question = self._mode.next_card()
        return self._question

    def answer(self, text: str) -> bool:
        """Mark an answer to the current card and return whether it was right.

        Raises:
            RuntimeError: If no card is waiting for an answer.
        """
        card = self._question
        if card is None:
            raise RuntimeError("There is no question to answer.")
        self._question = None
        correct = self._is_right(card, text)
        self.records.append(AnswerRecord(card, correct))
        self._mode.record_result(card, correct)
        return correct

    @property
    def stats(self) -> SessionStats:
        """The score so far. A card missed more than once is listed once."""
        missed = dict.fromkeys(
            record.card for record in self.records if not record.correct
        )
        return SessionStats(
            total=len(self.records),
            correct=sum(record.correct for record in self.records),
            missed=list(missed),
        )
