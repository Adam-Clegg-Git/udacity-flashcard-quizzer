"""Data types used throughout the app."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Flashcard:
    """A question and its answer."""

    front: str
    back: str
