# Prompts

i had Claude Code build the project one step at a time, from the nine step prompts
below. It drafted them from the project brief and a rules file from my earlier projects.
Each one was committed before the code for its step. [`ai_edit_log.md`](ai_edit_log.md)
has what came back and what changed.

## My rules file

These are three of its rules:

> Build one step at a time [...]: write the test, run it and see it fail, commit; write
> the code, run it and see it pass, commit. Then start the next step.

> Test names describe the behaviour they pin.

> Delete or weaken each guard on purpose and confirm a test fails.

## Checks

Three checks had no step prompt. Each came from a line in the brief, my rules file or
the rubric:

- **Trying to break the program:** the app "should crash gracefully with a helpful
  error message, not a stack trace" (brief).
- **Testing the tests:** "delete or weaken each guard on purpose and confirm a test
  fails" (rules file).
- **Checklist review:** "Review all AI-generated code using the provided checklist"
  (rubric).

## My final request

After reading through `quiz_engine.py`:

> look for issues and improve now as final prompt, then audit once more rubrick is
> satisfied

## Where each prompt is logged

| Prompt | Entry in [`ai_edit_log.md`](ai_edit_log.md) |
|---|---|
| Steps 1 to 4 | 1 to 4 |
| Trying to break the program | 5 |
| Steps 5 to 9 | 6 to 10 |
| Testing the tests | 11 |
| Checklist review | 12 |
| My final request | 13 |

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

### Step 2: quiz engine

> Create `utils/quiz_engine.py`. Use the Strategy pattern: an abstract
> `QuizMode` with `next_card()` (the next card, or `None` when finished) and
> `record_result(card, correct)`. Three modes: `SequentialMode` (file order),
> `RandomMode` (shuffled, never changing the caller's list, seedable for
> tests) and `AdaptiveMode`. Adaptive starts with the cards missed most in
> earlier sessions, then brings a card back a few cards after it is missed,
> until it is answered correctly or has been asked three times, so a session
> always ends. Use a `QuizModeFactory` to build a mode from its name, so a
> new mode needs no change outside its class and the factory. Add
> `QuizSession`, which takes a mode, checks answers ignoring case and extra
> spaces, and keeps the statistics: total questions, accuracy, missed terms.
> No `print` or `input` in this file. Tests first, in
> `tests/test_quiz_modes.py` and `tests/test_quiz_session.py`.

### Step 3: saved progress

> Adaptive mode should use mistakes from earlier sessions. Create
> `utils/history.py` with a `ProgressHistory` class that counts attempts and
> misses per card, for each deck, in one JSON file. `load(path)` gives an
> empty history if the file does not exist and raises `HistoryError` if it is
> damaged. `save(path)` must never leave a half-written file behind. It needs
> `record(deck, records)`, `miss_rates(deck)` for adaptive mode, and
> `progress(deck)` for a lifetime report. Two decks must not mix, even if
> they hold the same card. Tests first, in `tests/test_history.py`.

### Step 4: command line and screen output

> Create `utils/ui.py` with a `ConsoleUI` class that does all the printing
> and reading: a welcome line, the question, feedback (green for correct, red
> for incorrect, with the right answer), and a summary table with total
> questions, accuracy and the missed terms. Take the input function and
> output stream as arguments so tests need no real terminal. Colour only a
> real terminal, and respect `NO_COLOR`. Then `main.py`: `argparse` flags
> `-f/--file`, `-m/--mode`, `--stats` (show saved progress for the deck and
> exit) and `--history` (where progress is kept). Typing "exit", Ctrl+C or
> Ctrl+D ends the quiz and still shows the summary. Any bad file prints one
> line to stderr and exits with code 1, never a traceback. If progress cannot
> be read or saved, warn and carry on, and never overwrite a damaged file.
> Tests first, in `tests/test_ui.py`, `tests/test_main.py` and
> `tests/test_integration.py`.

### Step 5: a deck for new hires

> The brief asks for help with server acronyms. Add `data/server_acronyms.json`
> with 15 server and networking acronyms a new hire would need, none of them
> already in `glossary.json`. Leave out any acronym with more than one accepted
> meaning or spelling, because the app would mark a right answer wrong. Write the
> tests first.

### Step 6: review mode

> Add a fourth quiz mode called `review` that only asks cards missed in earlier
> sessions, worst first. It tests the claim that a new mode is one class in
> `quiz_engine.py` and one line in the factory, so say if anything else has to
> change. Decide what happens when there is nothing to review: it must not look
> like an error or show an empty summary. Write the tests first.

### Step 7: spelling mistakes

> Accept an answer with one small typo, but never for a short answer such as
> "def" or "len". Before writing code, find wrong answers that the rule would
> accept by accident, and tighten it. The brief says an answer is compared to the
> back of the card, so this must not change how the app works by default. Write
> the tests first.

### Step 8: exporting results

> Add `--export FILE`, which saves a session's results as CSV for a spreadsheet,
> in a new module `utils/exporter.py`. A card starting with `=`, `+`, `-` or `@`
> must not run as a formula. Never overwrite a file that already exists, because
> the path could be a deck. If the file cannot be written, print one line and exit
> with code 1, with no traceback and without losing saved progress. Check the path
> before the quiz starts, so nobody finishes a quiz and then loses the results.
> Write the tests first.

### Step 9: refactor the progress report

> `progress_report` in `utils/ui.py` picks the cards, adds up the totals, prints a
> table and prints the hardest cards. Split it into smaller functions without
> changing any test or any output.
