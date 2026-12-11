"""Load flashcard decks from JSON files and check that they are valid."""

import json
import unicodedata
from pathlib import Path
from typing import Any

from utils.models import Flashcard

# Unicode categories that could control the terminal (Cc, such as the escape that
# starts a colour code) or cannot be printed at all (Cs, half of a character).
_UNSAFE_CATEGORIES = {"Cc", "Cs"}
_SAFE_CONTROLS = {"\n", "\t"}
# Marks that change the direction of the text after them, so that a card can look
# like something it is not. Right-to-left languages work without them.
_UNSAFE_DIRECTIONS = {"LRE", "RLE", "LRO", "RLO", "PDF", "LRI", "RLI", "FSI", "PDI"}


class FlashcardLoadError(Exception):
    """A deck cannot be used. The message tells the user what to fix."""


def load_flashcards(path: str | Path) -> list[Flashcard]:
    """Return the cards in a deck file, in order.

    The file holds either a list of ``{"front": ..., "back": ...}`` objects or
    an object with that list under ``"cards"``.

    Raises:
        FlashcardLoadError: If the file cannot be read or is not a valid deck.
    """
    path = Path(path)
    data = _parse(_read(path), path)
    cards = [
        _to_flashcard(card, position)
        for position, card in enumerate(_find_cards(data, path), start=1)
    ]
    _check_fronts_differ(cards)
    return cards


def _read(path: Path) -> str:
    """Return the text in a file."""
    try:
        # Inside the try, because is_dir() can fail too on some Python versions.
        if path.is_dir():
            raise FlashcardLoadError(f"The deck is a folder, not a file: {path}")
        # "utf-8-sig" skips the mark that some Windows editors put at the start.
        return path.read_text(encoding="utf-8-sig")
    except FileNotFoundError as error:
        raise FlashcardLoadError(f"Deck not found: {path}") from error
    except UnicodeDecodeError as error:
        raise FlashcardLoadError(f"The deck is not UTF-8 text: {path}") from error
    except OSError as error:
        reason = error.strerror or str(error)
        raise FlashcardLoadError(f"Cannot read the deck {path}: {reason}") from error


def _parse(text: str, path: Path) -> Any:
    """Return the data that JSON text describes."""
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        raise FlashcardLoadError(
            f"{path} is not valid JSON: {error.msg} "
            f"(line {error.lineno}, column {error.colno})"
        ) from error
    except (RecursionError, ValueError) as error:
        raise FlashcardLoadError(
            f"{path} is not valid JSON for a deck: it has too many brackets inside "
            "each other, or a number that is too long."
        ) from error


def _find_cards(data: Any, path: Path) -> list[Any]:
    """Return the cards, not yet checked, from either format."""
    if isinstance(data, dict):
        data = data.get("cards")
    if not isinstance(data, list):
        raise FlashcardLoadError(
            f'{path} must hold a list of cards, or an object with a "cards" list.'
        )
    if not data:
        raise FlashcardLoadError(f"{path} has no cards.")
    return data


def _check_fronts_differ(cards: list[Flashcard]) -> None:
    """Refuse two cards with the same front, as their progress would be mixed up."""
    first_with: dict[str, int] = {}
    for position, card in enumerate(cards, start=1):
        front = card.front.casefold()
        if front in first_with:
            raise FlashcardLoadError(
                f'Card {position} has the same "front" as card {first_with[front]}.'
            )
        first_with[front] = position


def _to_flashcard(card: Any, position: int) -> Flashcard:
    """Check one card and return it. Positions count from 1."""
    if not isinstance(card, dict):
        raise FlashcardLoadError(
            f'Card {position} must be an object with "front" and "back".'
        )
    return Flashcard(
        front=_get_text(card, "front", position),
        back=_get_text(card, "back", position),
    )


def _get_text(card: dict[str, Any], field: str, position: int) -> str:
    """Return the text in one field of a card, without spaces around it."""
    text = card.get(field)
    if not isinstance(text, str) or not text.strip():
        raise FlashcardLoadError(f'Card {position} needs text in "{field}".')
    if any(_is_unsafe(character) for character in text):
        raise FlashcardLoadError(
            f'Card {position}: "{field}" has hidden control characters. Remove them.'
        )
    return text.strip()


def _is_unsafe(character: str) -> bool:
    """Return whether a character could control the terminal or disguise text."""
    if character in _SAFE_CONTROLS:
        return False
    return (
        unicodedata.category(character) in _UNSAFE_CATEGORIES
        or unicodedata.bidirectional(character) in _UNSAFE_DIRECTIONS
    )
