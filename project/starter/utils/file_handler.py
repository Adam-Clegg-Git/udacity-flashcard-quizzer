"""Load flashcard decks from JSON files and check that they are valid."""

import json
from pathlib import Path
from typing import Any

from utils.models import Flashcard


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
    return [
        _to_flashcard(card, position)
        for position, card in enumerate(_find_cards(data, path), start=1)
    ]


def _read(path: Path) -> str:
    """Return the text in a file."""
    if path.is_dir():
        raise FlashcardLoadError(f"The deck is a folder, not a file: {path}")
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError as error:
        raise FlashcardLoadError(f"Deck not found: {path}") from error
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


def _find_cards(data: Any, path: Path) -> list[Any]:
    """Return the cards, not yet checked, from either format."""
    if isinstance(data, dict):
        data = data.get("cards")
        if not isinstance(data, list):
            raise FlashcardLoadError(f'{path} needs a "cards" list.')
    if not isinstance(data, list):
        raise FlashcardLoadError(
            f'{path} must hold a list of cards, or an object with a "cards" list.'
        )
    if not data:
        raise FlashcardLoadError(f"{path} has no cards.")
    return data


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
    return text.strip()
