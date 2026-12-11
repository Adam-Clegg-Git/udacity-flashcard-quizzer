"""Tests for checking answers and keeping score."""

import pytest

from utils.models import Flashcard
from utils.quiz_engine import (
    AdaptiveMode,
    QuizSession,
    SequentialMode,
    is_close,
    is_correct,
)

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


# Accepting a typo


@pytest.mark.parametrize(
    "answer",
    [
        "Domain Name System",
        "Domain Nme System",
        "Domain Namee System",
        "Domain Nane System",
        "Domian Name System",
        "domain  name  systme",
    ],
    ids=["exact", "missing", "extra", "wrong", "swapped", "swapped in lower case"],
)
def test_is_close_accepts_up_to_one_typo(answer: str) -> None:
    assert is_close(DNS, answer)


@pytest.mark.parametrize(
    "answer",
    [
        "",
        "DNS",
        "Domain System",
        "Domian Nmae System",
        "Domain Nxxe System",
        "Domain Name Stem",
        "Domain Name Syxxstem",
    ],
)
def test_is_close_rejects_more_than_one_typo(answer: str) -> None:
    assert not is_close(DNS, answer)


@pytest.mark.parametrize("right", ["def", "IPv4", "port 80"])
def test_is_close_accepts_a_short_answer_that_is_exact(right: str) -> None:
    assert is_close(Flashcard("question", right), right.upper())


@pytest.mark.parametrize(
    ("right", "wrong"),
    [
        ("def", "de"),
        ("len", "lan"),
        ("for", "four"),
        ("bool", "boot"),
        ("IPv4", "IPv6"),
        ("port 80", "port 81"),
    ],
)
def test_is_close_rejects_any_typo_in_a_short_answer(right: str, wrong: str) -> None:
    assert not is_close(Flashcard("question", right), wrong)


@pytest.mark.parametrize(
    ("right", "accepted"), [("letters", False), ("lettered", True)]
)
def test_is_close_counts_eight_characters_as_long(right: str, accepted: bool) -> None:
    assert is_close(Flashcard("question", right), right[:-1]) is accepted


@pytest.mark.parametrize(
    ("right", "wrong"),
    [
        ("symmetric key", "asymmetric key"),
        ("inbound rule", "unbound rule"),
        ("a typical load", "a atypical load"),
    ],
)
def test_is_close_rejects_a_word_with_another_first_letter(
    right: str, wrong: str
) -> None:
    """One letter at the start of a word can reverse its meaning."""
    assert not is_close(Flashcard("question", right), wrong)


@pytest.mark.parametrize("wrong", ["SHA 255 hash", "SHA 2566 hash", "SHA 26 hash"])
def test_is_close_rejects_another_number(wrong: str) -> None:
    assert not is_close(Flashcard("question", "SHA 256 hash"), wrong)


@pytest.mark.parametrize(("allowed", "expected"), [(False, False), (True, True)])
def test_session_accepts_a_typo_only_if_allowed(allowed: bool, expected: bool) -> None:
    session = QuizSession(SequentialMode([DNS]), allow_typos=allowed)
    session.next_card()

    assert session.answer("Domian Name System") is expected
    assert session.stats.correct == int(expected)


def test_session_does_not_accept_a_typo_unless_told_to() -> None:
    session = QuizSession(SequentialMode([DNS]))
    session.next_card()

    assert session.answer("Domian Name System") is False


def test_session_that_allows_typos_still_rejects_wrong_answers() -> None:
    session = QuizSession(SequentialMode([DNS]), allow_typos=True)
    session.next_card()

    assert session.answer("Secure Shell") is False
