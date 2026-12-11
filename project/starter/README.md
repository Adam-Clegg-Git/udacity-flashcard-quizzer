# Flashcard Quizzer

A command-line app that quizzes you on flashcards from a JSON file. It asks
cards in order, shuffled, adaptively, or only the ones you missed before. It
remembers how you did between sessions.

## Features

- **Four quiz modes:** sequential, random, adaptive and review.
- **Adaptive practice:** starts with the cards you missed most in earlier
  sessions, and brings a card back when you miss it again.
- **Review mode:** asks only the cards you missed in earlier sessions.
- **Saved progress:** kept per deck. `--stats` shows your accuracy and
  hardest cards.
- **Session summary:** total questions, accuracy and the terms you missed,
  even if you stop early.
- **Coloured feedback:** green for correct, red for incorrect, only on a real
  terminal. Set `NO_COLOR=1` to turn it off.
- **Spelling help:** `--allow-typos` accepts one small mistake in a longer answer.
- **Export:** `--export` saves the results as CSV for a spreadsheet.
- **Clear errors:** a bad deck gives one line saying what to fix, never a
  traceback.
- **Safe decks:** a card with hidden characters that could control the terminal
  or disguise its text is refused.

## Setup

You need Python 3.10 or higher (tested on 3.10 and 3.14). The app itself uses only
the standard library.
The packages in `requirements.txt` are for testing and code quality.

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
python -m pip install -r requirements.txt
```

## Usage

Run these from this folder:

```bash
python main.py --file data/glossary.json                    # in order
python main.py --mode random --file data/glossary.json      # shuffled
python main.py -m adaptive -f data/python_basics.json       # adaptive
python main.py -m review -f data/glossary.json              # cards you missed
python main.py -f data/glossary.json --allow-typos          # forgive a typo
python main.py -f data/glossary.json --export results.csv   # save the results
python main.py -f data/glossary.json --stats                # saved progress
python main.py --help
```

| Flag | Meaning |
|---|---|
| `-f`, `--file FILE` | The deck to use. Required. |
| `-m`, `--mode MODE` | `sequential` (default), `random`, `adaptive` or `review`. |
| `--allow-typos` | Accept a longer answer with one spelling mistake. |
| `--stats` | Show saved progress for the deck and exit. |
| `--export FILE` | Save the results as CSV in a new file. Not with `--stats`. |
| `--history FILE` | Where progress is saved. Default: `quiz_history.json` beside `main.py`. |

Type `exit`, or press Ctrl+C, to stop. Answers ignore case and extra spaces.

The exit code is 0 normally, 1 if a file could not be used, and 2 for a wrong
flag.

### Example

```
$ python main.py -f data/glossary.json
Flashcard Quizzer: 10 cards, sequential mode.
Type "exit" or press Ctrl+C to stop.

1. API
Your answer: application programming interface
Correct!

2. CDN
Your answer: content network
Incorrect. The answer is: Content Delivery Network

3. CPU
Your answer: exit

Session summary
+-----------------+-------+
| Total questions |     2 |
| Correct         |     1 |
| Accuracy        | 50.0% |
+-----------------+-------+
Terms missed:
  CDN: Content Delivery Network
```

## Decks

| Deck in `data/` | Cards |
|---|---|
| `glossary.json` | 10 computing acronyms |
| `server_acronyms.json` | 15 server and networking acronyms |
| `python_basics.json` | 8 questions about Python |

### Making a deck

Save a UTF-8 JSON file in either format. Every card needs text in `front` and
`back`.

```json
[{"front": "API", "back": "Application Programming Interface"}]
```

```json
{"cards": [{"front": "API", "back": "Application Programming Interface"}]}
```

Each card needs a different front, as progress is saved by front. Avoid a card
whose answer is the word "exit", because typing it ends the quiz.

## How it works

```
main.py                  reads the flags, connects everything, sets the exit code
 ├── file_handler.py     loads a deck, or explains what is wrong with it
 ├── quiz_engine.py      quiz modes, answer checking, statistics (no input or output)
 ├── history.py          saves and loads progress
 ├── exporter.py         saves results as CSV
 └── ui.py               everything printed or typed

models.py                the Flashcard type that they all share
```

### Design patterns

```
QuizSession ──asks for the next card──> QuizMode (abstract)
                                         ├── SequentialMode
                                         ├── RandomMode
                                         ├── AdaptiveMode
                                         └── ReviewMode

--mode name ──> QuizModeFactory ──creates one of the four modes
```

#### Strategy: `QuizMode` (`utils/quiz_engine.py`)

- **What:** `QuizMode` is an abstract class with one job, choosing the next card.
  Each mode is a subclass.
- **Why:** the modes are different algorithms for the same task. `QuizSession` works
  with any of them and never checks which it has, so adding review mode did not
  change it.
- **Trade-off:** four classes where a few `if` statements would have worked.

#### Factory: `QuizModeFactory` (`utils/quiz_engine.py`)

- **What:** builds a mode from its name.
- **Why:** only one place knows which modes exist. The `--mode` choices come from
  it too, so they cannot disagree. Adding spaced repetition means one class and
  one line here.
- **Trade-off:** one more step to follow when reading the code.

### How adaptive mode chooses

1. Cards are sorted by how often you got them wrong before, worst first.
2. A card you miss comes back after two other cards, or sooner if fewer are left.
3. Each card is asked at most three times, so a session always ends.

### When a typo is accepted

Only with `--allow-typos`. The answer may have one letter missing, added, wrong or
swapped with the next. Answers under eight characters must be exact, as must every
number and the first letter of each word, so that "asymmetric key" is never accepted
for "symmetric key".

### Other decisions

- **Logic has no input or output.** `quiz_engine.py` never prints or reads, so it
  is tested without a keyboard. `ConsoleUI` is given its input and output, so it
  is too.
- **One exception type per module.** Modules raise `FlashcardLoadError`,
  `HistoryError` or `ExportError`. Only `main.py` turns them into messages and exit codes.
- **Saved progress is never half-written.** It goes to a temporary file that then
  replaces the old one, before the summary is shown. A damaged file gives a warning and is left alone.
- **Exports are safe.** They never overwrite a file, the path is checked before the
  quiz starts, and a card starting with `=` cannot run as a formula.
- **Decks are not trusted.** A card holding terminal control codes is refused,
  because it could clear the screen. So is one holding the invisible characters
  that change text direction, because they can disguise what it says.

## Tests and code quality

```bash
python -m pytest --cov=. --cov-report=html   # open htmlcov/index.html
python -m black --check .
python -m isort --check .
python -m flake8 .
python -m mypy .
```

291 tests, 99% coverage, and no errors from any tool. The saved results are in
[`docs/coverage_report.txt`](docs/coverage_report.txt) and
[`docs/quality_report.txt`](docs/quality_report.txt).

| Test file | Covers |
|---|---|
| `test_flashcard_loader.py` | Both deck formats, and many kinds of bad deck |
| `test_quiz_modes.py` | The four modes and the factory |
| `test_quiz_session.py` | Answer checking, typos and statistics |
| `test_history.py` | Saving, loading and damaged progress files |
| `test_exporter.py` | CSV output, and paths that cannot be used |
| `test_ui.py` | What is printed, colours and the summary table |
| `test_main.py` | Flags, exit codes, Ctrl+C and error messages |
| `test_integration.py` | Whole sessions run as the real program |

## Where each requirement is met

| Requirement | Code | Test |
|---|---|---|
| Both JSON formats | `load_flashcards` in `file_handler.py` | `test_load_valid_flashcards_array`, `test_load_valid_flashcards_object` |
| Friendly error for a bad file | `FlashcardLoadError`, `main` | `test_load_invalid_json`, `test_load_missing_required_field`, `test_malformed_deck_shows_no_traceback` |
| Case-insensitive answers | `is_correct` in `quiz_engine.py` | `test_is_correct_ignores_case_and_spacing` |
| Strategy | `QuizMode` and its four subclasses | `test_every_mode_asks_each_card_once_when_all_are_correct` |
| Factory | `QuizModeFactory` | `test_quiz_mode_factory` |
| Adaptive repeats missed cards | `AdaptiveMode` | `test_adaptive_mode_behavior` |
| Green and red feedback | `ConsoleUI.feedback` in `ui.py` | `test_feedback_for_a_correct_answer_is_green`, `test_feedback_for_a_wrong_answer_is_red_and_shows_the_answer` |
| Summary table and missed terms | `ConsoleUI.summary` | `test_summary_is_laid_out_as_a_table` |
| "exit" and Ctrl+C | `ConsoleUI.ask`, `ask_questions` in `main.py` | `test_leaving_early_still_shows_the_summary` |
| `-f`, `-m`, `--stats` | `build_parser` in `main.py` | `test_help_lists_every_flag`, `test_stats_shows_saved_progress_without_starting_a_quiz` |
| Whole session | All of it | `test_full_session` |
| New feature: saved progress | `ProgressHistory` in `history.py` | `test_answers_are_saved_for_next_time` |
| New feature: adaptive learns across sessions | `AdaptiveMode`, `miss_rates` | `test_adaptive_mode_starts_with_the_card_missed_last_session` |
| New feature: lifetime report | `ConsoleUI.progress_report` | `test_progress_report_shows_totals_and_hardest_cards_first` |
| New feature: review mode | `ReviewMode` | `test_review_mode_asks_only_the_cards_missed_before_worst_first` |
| New feature: spelling help | `is_close` in `quiz_engine.py` | `test_is_close_accepts_up_to_one_typo`, `test_a_typo_is_only_accepted_with_the_flag` |
| New feature: export | `exporter.py` | `test_export_saves_the_results_and_says_so`, `test_export_never_overwrites_a_file` |
| New feature: unsafe decks refused | `_is_unsafe` in `file_handler.py` | `test_load_text_that_could_control_the_terminal_is_rejected`, `test_load_text_that_could_be_shown_in_disguise_is_rejected` |

## Project documents

- [`docs/final_report.md`](docs/final_report.md): the project report
- [`docs/ai_edit_log.md`](docs/ai_edit_log.md): how AI was used and what was
  changed
- [`docs/prompts.md`](docs/prompts.md): the prompts used

## License

[License](../../LICENSE.txt)
