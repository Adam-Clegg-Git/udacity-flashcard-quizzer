"""The Flashcard Quizzer command line. Run it with --help to see the flags."""

import argparse
import io
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from utils.exporter import ExportError, check_can_export, export_results
from utils.file_handler import FlashcardLoadError, load_flashcards
from utils.history import HistoryError, ProgressHistory
from utils.quiz_engine import QuizModeFactory, QuizSession, is_correct
from utils.ui import ConsoleUI, supports_color

DEFAULT_HISTORY = Path(__file__).resolve().parent / "quiz_history.json"


def build_parser() -> argparse.ArgumentParser:
    """Return what reads the command line."""
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="Quiz yourself with flashcards from a JSON file.",
    )
    parser.add_argument(
        "-f", "--file", type=Path, required=True, help="the deck of flashcards"
    )
    parser.add_argument(
        "-m",
        "--mode",
        type=str.lower,
        choices=QuizModeFactory.names(),
        default="sequential",
        help="how to choose the next card (default: %(default)s)",
    )
    parser.add_argument(
        "--allow-typos",
        action="store_true",
        help="accept a long answer with one spelling mistake",
    )
    either = parser.add_mutually_exclusive_group()
    either.add_argument(
        "--stats",
        action="store_true",
        help="show your saved progress on the deck, without a quiz",
    )
    either.add_argument(
        "--export",
        type=Path,
        metavar="FILE",
        help="save the results as CSV in a new file",
    )
    parser.add_argument(
        "--history",
        type=Path,
        default=DEFAULT_HISTORY,
        metavar="FILE",
        help="where to save progress (default: quiz_history.json beside main.py)",
    )
    return parser


def play(args: argparse.Namespace, ui: ConsoleUI) -> None:
    """Hold a quiz, show the summary, and save the progress and any export.

    The quiz goes ahead even if progress cannot be loaded or saved. A progress
    file that is damaged is left as it is, in case it can be repaired.

    Raises:
        FlashcardLoadError: If the deck cannot be used.
        ExportError: If the results cannot be exported.
    """
    cards = load_flashcards(args.file)
    if args.export:
        check_can_export(args.export)
        if os.path.realpath(args.export) == os.path.realpath(args.history):
            raise ExportError("--export and --history cannot be the same file.")
    history: ProgressHistory | None = None
    try:
        history = ProgressHistory.load(args.history)
    except HistoryError as error:
        warn(f"{error}. Progress will not be saved.")
    miss_rates = history.miss_rates(args.file) if history else {}

    mode = QuizModeFactory.create(args.mode, cards, miss_rates)
    if not mode.cards_left:
        ui.nothing_to_review()
        return
    session = QuizSession(mode, allow_typos=args.allow_typos)
    ui.welcome(mode.cards_left, args.mode)
    ask_questions(session, ui)

    # Save before showing the summary, so a broken screen cannot lose the answers.
    if history and session.records:
        history.record(args.file, session.records)
        try:
            history.save(args.history)
        except HistoryError as error:
            warn(str(error))
    export_failed: ExportError | None = None
    if args.export and session.records:
        try:
            export_results(args.export, session.records)
        except ExportError as error:
            export_failed = error
    ui.summary(session.stats)
    if export_failed:
        raise export_failed
    if args.export and session.records:
        ui.exported(args.export)


def ask_questions(session: QuizSession, ui: ConsoleUI) -> None:
    """Ask cards until there are no more or the user stops."""
    number = 0
    try:
        while card := session.next_card():
            number += 1
            answer = ui.ask(card, number)
            if answer is None:
                return
            correct = session.answer(answer)
            ui.feedback(card, correct, exact=is_correct(card, answer))
    except KeyboardInterrupt:
        ui.new_line()


def show_progress(args: argparse.Namespace, ui: ConsoleUI) -> None:
    """Show the progress saved for the deck.

    Raises:
        FlashcardLoadError: If the deck cannot be used.
        HistoryError: If the progress cannot be loaded.
    """
    cards = load_flashcards(args.file)
    history = ProgressHistory.load(args.history)
    ui.progress_report(cards, history.progress(args.file))


def warn(message: str) -> None:
    """Tell the user about a problem that does not stop the quiz."""
    print(f"Warning: {message}", file=sys.stderr)


def prepare_console() -> None:
    """Make sure that no console can crash the program.

    Characters that it cannot show or send are replaced. If the input or output is
    closed, there is nothing to read or the output is thrown away.
    """
    if sys.stdin is None:
        sys.stdin = open(os.devnull, encoding="utf-8")
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(errors="replace")


def discard_output() -> None:
    """Throw away any output not yet written, so Python does not try again."""
    os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())


def main(argv: Sequence[str] | None = None) -> int:
    """Run the app and return its exit code."""
    args = build_parser().parse_args(argv)
    prepare_console()
    ui = ConsoleUI(input, sys.stdout, supports_color(sys.stdout, os.environ))
    try:
        if args.stats:
            show_progress(args, ui)
        else:
            play(args, ui)
        sys.stdout.flush()
    except (FlashcardLoadError, HistoryError, ExportError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        pass  # Ctrl+C while loading or saving. There is nothing to add.
    except BrokenPipeError:
        discard_output()  # The program reading the output has stopped, as head does.
    except OSError as error:
        discard_output()
        print(f"Error: Cannot write the output: {error.strerror}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
