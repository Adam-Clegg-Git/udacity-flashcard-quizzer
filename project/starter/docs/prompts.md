# Prompts

Claude Code wrote the step prompts below from the project brief. Each one was
committed before the code for its step.

## Build step prompts

### Step 1: data layer

> Create `utils/models.py` with a frozen `Flashcard` dataclass (`front`,
> `back`), and `utils/file_handler.py` with `load_flashcards(path)`.
> Accept both JSON formats: a list of `{"front", "back"}` objects, and
> `{"cards": [...]}`. Raise one exception type, `FlashcardLoadError`, with a
> message a user can act on, for: a missing file, a directory, an unreadable
> file, malformed JSON (give the line and column), the wrong top-level type,
> an empty deck, and a card that is not an object or whose `front` or `back`
> is missing, not text, or blank (give the card's number). No bare `except`.
> Type hints everywhere, standard library only. Write the tests first, in
> `tests/test_flashcard_loader.py`.
