"""Tests for the quiz modes (Strategy) and what builds them (Factory)."""

import random

import pytest

from utils.models import Flashcard
from utils.quiz_engine import (
    AdaptiveMode,
    QuizMode,
    QuizModeFactory,
    RandomMode,
    ReviewMode,
    SequentialMode,
)

A, B, C, D, E = DECK = [Flashcard(letter, f"answer {letter}") for letter in "ABCDE"]
MODES = QuizModeFactory.names()
ALL_MISSED = {card.front: 0.5 for card in DECK}


def play(mode: QuizMode, missed: list[Flashcard] | None = None) -> list[Flashcard]:
    """Return the cards a mode asks if the given cards are always missed."""
    asked: list[Flashcard] = []
    while (card := mode.next_card()) is not None:
        asked.append(card)
        assert len(asked) <= 50, "the quiz does not end"
        mode.record_result(card, correct=card not in (missed or []))
    return asked


# The factory


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("sequential", SequentialMode),
        ("random", RandomMode),
        ("adaptive", AdaptiveMode),
        ("review", ReviewMode),
    ],
)
def test_quiz_mode_factory(name: str, expected: type[QuizMode]) -> None:
    assert type(QuizModeFactory.create(name, DECK)) is expected


def test_quiz_mode_factory_accepts_a_name_in_capitals() -> None:
    assert type(QuizModeFactory.create("ADAPTIVE", DECK)) is AdaptiveMode


def test_quiz_mode_factory_rejects_an_unknown_name_and_lists_the_known_ones() -> None:
    with pytest.raises(
        ValueError, match="'backwards'.*sequential, random, adaptive, review"
    ):
        QuizModeFactory.create("backwards", DECK)


def test_quiz_mode_factory_gives_adaptive_mode_the_past_misses() -> None:
    mode = QuizModeFactory.create("adaptive", DECK, miss_rates={"E": 1.0})

    assert mode.next_card() == E


# Every mode


def test_quiz_mode_is_abstract() -> None:
    with pytest.raises(TypeError, match="abstract"):
        QuizMode(DECK)  # type: ignore[abstract]


@pytest.mark.parametrize("name", MODES)
def test_every_mode_asks_each_card_once_when_all_are_correct(name: str) -> None:
    asked = play(QuizModeFactory.create(name, DECK, ALL_MISSED))

    assert sorted(asked, key=lambda card: card.front) == DECK


@pytest.mark.parametrize("name", MODES)
def test_every_mode_leaves_the_callers_deck_unchanged(name: str) -> None:
    deck = list(DECK)

    play(QuizModeFactory.create(name, deck, ALL_MISSED), missed=[A, E])

    assert deck == DECK


@pytest.mark.parametrize("name", MODES)
def test_every_mode_has_no_more_cards_once_finished(name: str) -> None:
    mode = QuizModeFactory.create(name, DECK, ALL_MISSED)
    play(mode)

    assert mode.next_card() is None


@pytest.mark.parametrize("name", MODES)
def test_every_mode_rejects_an_empty_deck(name: str) -> None:
    with pytest.raises(ValueError, match="at least one card"):
        QuizModeFactory.create(name, [])


# Sequential mode


def test_sequential_mode_asks_in_deck_order() -> None:
    assert play(SequentialMode(DECK)) == DECK


def test_sequential_mode_does_not_repeat_a_missed_card() -> None:
    assert play(SequentialMode(DECK), missed=DECK) == DECK


# Random mode


def test_random_mode_shuffles_with_the_generator_it_is_given() -> None:
    expected = list(DECK)
    random.Random(3).shuffle(expected)

    assert expected != DECK
    assert play(RandomMode(DECK, random.Random(3))) == expected


def test_random_mode_does_not_repeat_a_missed_card() -> None:
    assert len(play(RandomMode(DECK), missed=DECK)) == len(DECK)


def test_random_mode_changes_the_order_between_quizzes() -> None:
    orders = {tuple(play(RandomMode(DECK))) for _ in range(50)}

    assert len(orders) > 1


# Adaptive mode


def test_adaptive_mode_behavior() -> None:
    """A missed card is asked again, until it is answered correctly."""
    mode = AdaptiveMode(DECK)
    answers = {B: [False, True]}
    asked = []
    while (card := mode.next_card()) is not None:
        asked.append(card)
        mode.record_result(card, answers[card].pop(0) if card in answers else True)

    assert asked == [A, B, C, D, B, E]


def test_adaptive_mode_asks_two_other_cards_before_a_missed_one_returns() -> None:
    assert play(AdaptiveMode(DECK), missed=[A]) == [A, B, C, A, D, E, A]


def test_adaptive_mode_waits_for_fewer_cards_near_the_end() -> None:
    assert play(AdaptiveMode(DECK), missed=[D]) == [A, B, C, D, E, D, D]


def test_adaptive_mode_repeats_at_once_when_no_other_cards_are_left() -> None:
    assert play(AdaptiveMode([A]), missed=[A]) == [A, A, A]


def test_adaptive_mode_ends_even_if_every_answer_is_wrong() -> None:
    asked = play(AdaptiveMode(DECK), missed=DECK)

    assert [asked.count(card) for card in DECK] == [3, 3, 3, 3, 3]


def test_adaptive_mode_asks_a_card_listed_twice_at_most_three_times() -> None:
    assert play(AdaptiveMode([A, B, A]), missed=[A]).count(A) == 3


def test_adaptive_mode_starts_with_the_cards_missed_most_before() -> None:
    mode = AdaptiveMode(DECK, miss_rates={"B": 0.25, "D": 0.75})

    assert play(mode) == [D, B, A, C, E]


def test_adaptive_mode_ignores_past_misses_of_cards_not_in_the_deck() -> None:
    assert play(AdaptiveMode(DECK, miss_rates={"Z": 1.0})) == DECK


# Review mode


def test_review_mode_asks_only_the_cards_missed_before_worst_first() -> None:
    mode = ReviewMode(DECK, {"A": 0.0, "B": 0.25, "D": 0.75})

    assert play(mode) == [D, B]


def test_review_mode_does_not_repeat_a_missed_card() -> None:
    assert play(ReviewMode(DECK, ALL_MISSED), missed=DECK) == DECK


@pytest.mark.parametrize("miss_rates", [None, {}, {"A": 0.0}, {"Z": 1.0}])
def test_review_mode_has_no_cards_if_none_were_missed(
    miss_rates: dict[str, float] | None,
) -> None:
    mode = ReviewMode(DECK, miss_rates)

    assert mode.cards_left == 0
    assert mode.next_card() is None


# Counting the cards


def test_cards_left_goes_down_as_cards_are_asked() -> None:
    mode = SequentialMode(DECK)
    mode.next_card()
    mode.next_card()

    assert mode.cards_left == 3
