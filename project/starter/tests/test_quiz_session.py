"""Tests for checking answers and keeping score."""

import pytest

from utils.models import Flashcard
from utils.quiz_engine import AdaptiveMode, QuizSession, SequentialMode, is_correct

DNS = Flashcard("DNS", "Domain Name System")
SSH = Flashcard("SSH", "Secure Shell")


@pytest.fixture
def session() -> QuizSession:
    """Return a quiz that asks DNS, then SSH."""
    return QuizSession(SequentialMode([DNS, SSH]))


# Checking answers


@pytest.mark.parametrize(
    "answer", ["Domain Name System", "domain name system", "  DOMAIN\tname   System\n"]
)
def test_is_correct_ignores_case_and_spacing(answer: str) -> None:
    assert is_correct(DNS, answer)


@pytest.mark.parametrize(
    "answer",
    ["", "  ", "DNS", "Domain Name", "Domain Name Systems", "DomainNameSystem"],
)
def test_is_correct_rejects_any_other_answer(answer: str) -> None:
    assert not is_correct(DNS, answer)


def test_is_correct_ignores_how_an_accent_is_stored() -> None:
    """Keyboards differ: one may send e with an accent as two characters."""
    assert is_correct(Flashcard("coffee", "caf\u00e9"), "cafe\u0301")


# Keeping score


def test_session_asks_the_cards_its_mode_chooses(session: QuizSession) -> None:
    assert [session.next_card() for _ in range(3)] == [DNS, SSH, None]


def test_session_counts_right_and_wrong_answers(session: QuizSession) -> None:
    session.next_card()
    assert session.answer("domain name system") is True
    session.next_card()
    assert session.answer("super shell") is False

    assert session.stats.total == 2
    assert session.stats.correct == 1
    assert session.stats.accuracy == 50.0
    assert session.stats.missed == [SSH]


def test_session_with_no_answers_has_an_accuracy_of_zero(session: QuizSession) -> None:
    assert session.stats.total == 0
    assert session.stats.accuracy == 0.0
    assert session.stats.missed == []


def test_session_does_not_count_a_question_left_unanswered(
    session: QuizSession,
) -> None:
    session.next_card()

    assert session.stats.total == 0


def test_session_lists_a_card_missed_twice_only_once() -> None:
    session = QuizSession(AdaptiveMode([DNS]))
    session.next_card()
    session.answer("wrong")
    session.next_card()
    session.answer("wrong again")

    assert session.stats.total == 2
    assert session.stats.missed == [DNS]


def test_session_still_lists_a_missed_card_that_was_right_later() -> None:
    session = QuizSession(AdaptiveMode([DNS]))
    session.next_card()
    session.answer("wrong")
    session.next_card()
    session.answer("domain name system")

    assert session.stats.missed == [DNS]


def test_session_tells_the_mode_which_answers_were_wrong() -> None:
    session = QuizSession(AdaptiveMode([DNS, SSH]))
    session.next_card()
    session.answer("wrong")
    session.next_card()
    session.answer("secure shell")

    assert session.next_card() == DNS


def test_session_rejects_an_answer_before_any_question(session: QuizSession) -> None:
    with pytest.raises(RuntimeError, match="no question"):
        session.answer("domain name system")


def test_session_rejects_a_second_answer_to_a_question(session: QuizSession) -> None:
    session.next_card()
    session.answer("wrong")

    with pytest.raises(RuntimeError, match="no question"):
        session.answer("domain name system")
    assert session.stats.total == 1
