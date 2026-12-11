"""Tests for loading flashcard decks from JSON files."""

import json
from pathlib import Path
from typing import Any

import pytest

from utils.file_handler import FlashcardLoadError, load_flashcards
from utils.models import Flashcard

DATA = Path(__file__).resolve().parent.parent / "data"
API = {"front": "API", "back": "Application Programming Interface"}
DNS = {"front": "DNS", "back": "Domain Name System"}
CARDS = [
    Flashcard("API", "Application Programming Interface"),
    Flashcard("DNS", "Domain Name System"),
]


@pytest.fixture
def deck(tmp_path: Path) -> Path:
    """Return the path of a deck file that does not exist yet."""
    return tmp_path / "deck.json"


def save(path: Path, content: Any) -> Path:
    """Save content as JSON and return the path."""
    path.write_text(json.dumps(content), encoding="utf-8")
    return path


# Decks that load


def test_load_valid_flashcards_array(deck: Path) -> None:
    assert load_flashcards(save(deck, [API, DNS])) == CARDS


def test_load_valid_flashcards_object(deck: Path) -> None:
    assert load_flashcards(save(deck, {"cards": [API, DNS]})) == CARDS


@pytest.mark.parametrize(
    ("name", "count"), [("glossary.json", 10), ("python_basics.json", 8)]
)
def test_load_sample_deck(name: str, count: int) -> None:
    assert len(load_flashcards(DATA / name)) == count


def test_load_accepts_a_path_given_as_text(deck: Path) -> None:
    save(deck, [API, DNS])

    assert load_flashcards(str(deck)) == CARDS


def test_load_trims_spaces_around_text(deck: Path) -> None:
    save(deck, [{"front": "  DNS ", "back": "\tDomain Name System\n"}])

    assert load_flashcards(deck) == [CARDS[1]]


def test_load_ignores_fields_it_does_not_know(deck: Path) -> None:
    save(deck, [{**DNS, "difficulty": 3}])

    assert load_flashcards(deck) == [CARDS[1]]


def test_flashcard_cannot_be_changed() -> None:
    with pytest.raises(AttributeError):
        CARDS[0].front = "changed"  # type: ignore[misc]


# Files that cannot be read


def test_load_missing_file_names_the_file(deck: Path) -> None:
    with pytest.raises(FlashcardLoadError, match="not found.*deck.json"):
        load_flashcards(deck)


def test_load_directory_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(FlashcardLoadError, match="not a file"):
        load_flashcards(tmp_path)


def test_load_unreadable_file_is_rejected(
    deck: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    save(deck, [API])

    def refuse(*args: Any, **kwargs: Any) -> str:
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(Path, "read_text", refuse)
    with pytest.raises(FlashcardLoadError, match="Permission denied"):
        load_flashcards(deck)


# Files that are not a deck


def test_load_invalid_json(deck: Path) -> None:
    """The message says where the mistake is."""
    deck.write_text('[\n  {"front": "API",]\n', encoding="utf-8")

    with pytest.raises(FlashcardLoadError, match="line 2, column"):
        load_flashcards(deck)


@pytest.mark.parametrize("content", ["text", 42, None, True])
def test_load_wrong_top_level_type_is_rejected(deck: Path, content: Any) -> None:
    with pytest.raises(FlashcardLoadError, match="list of cards"):
        load_flashcards(save(deck, content))


@pytest.mark.parametrize("content", [{}, {"decks": [API]}, {"cards": API}])
def test_load_object_without_a_list_of_cards_is_rejected(
    deck: Path, content: Any
) -> None:
    with pytest.raises(FlashcardLoadError, match='"cards" list'):
        load_flashcards(save(deck, content))


@pytest.mark.parametrize("content", [[], {"cards": []}])
def test_load_empty_deck_is_rejected(deck: Path, content: Any) -> None:
    with pytest.raises(FlashcardLoadError, match="no cards"):
        load_flashcards(save(deck, content))


# Cards that are not valid


@pytest.mark.parametrize("card", ["API", 7, None, ["API", "Interface"]])
def test_load_card_that_is_not_an_object_is_rejected(deck: Path, card: Any) -> None:
    with pytest.raises(FlashcardLoadError, match="Card 2 must be an object"):
        load_flashcards(save(deck, [API, card]))


@pytest.mark.parametrize("field", ["front", "back"])
def test_load_missing_required_field(deck: Path, field: str) -> None:
    """The message gives the card's position and the field it lacks."""
    incomplete = {key: text for key, text in DNS.items() if key != field}

    with pytest.raises(FlashcardLoadError, match=f'Card 2 .*"{field}"'):
        load_flashcards(save(deck, [API, incomplete]))


@pytest.mark.parametrize("value", ["", "  \n", None, 7, ["API"]])
@pytest.mark.parametrize("field", ["front", "back"])
def test_load_field_without_text_is_rejected(
    deck: Path, field: str, value: Any
) -> None:
    with pytest.raises(FlashcardLoadError, match=f'Card 1 .*"{field}"'):
        load_flashcards(save(deck, [{**API, field: value}]))
