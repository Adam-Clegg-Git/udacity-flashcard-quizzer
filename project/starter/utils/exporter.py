"""Save the results of a quiz as CSV, for a spreadsheet."""

import csv
import os
from collections.abc import Iterable
from pathlib import Path

from utils.quiz_engine import AnswerRecord

# What a cell starts with if a spreadsheet would run it as a formula.
_FORMULA_STARTS = ("=", "+", "-", "@")


class ExportError(Exception):
    """Results cannot be saved. The message tells the user why."""


def check_can_export(path: Path) -> None:
    """Check that results can be saved, before there are any to lose.

    Raises:
        ExportError: If there is a file there already, or one cannot be created.
    """
    try:
        # Not exists(), which ignores some errors, and which ones depends on the
        # version of Python.
        path.lstat()
    except FileNotFoundError:
        pass
    except OSError as error:
        raise _cannot_save(path, error.strerror) from error
    else:
        raise _already_exists(path)
    if not path.parent.is_dir():
        raise ExportError(f"There is no folder called {path.parent}")
    if not os.access(path.parent, os.W_OK):
        raise _cannot_save(path, "You are not allowed to write in that folder")


def export_results(path: Path, records: Iterable[AnswerRecord]) -> None:
    """Save a row for each answer, in the order they were given.

    Raises:
        ExportError: If there is a file there already, or one cannot be written.
    """
    created = False
    try:
        # Mode "x" never overwrites a file. Excel needs the mark that "utf-8-sig"
        # adds at the start to know that the file is UTF-8.
        with path.open("x", encoding="utf-8-sig", newline="") as file:
            created = True
            writer = csv.writer(file)
            writer.writerow(["Front", "Back", "Result"])
            for record in records:
                result = "correct" if record.correct else "incorrect"
                card = record.card
                writer.writerow([_as_text(card.front), _as_text(card.back), result])
    except FileExistsError as error:
        raise _already_exists(path) from error
    except OSError as error:
        if created:
            path.unlink(missing_ok=True)
        raise _cannot_save(path, error.strerror) from error


def _as_text(value: str) -> str:
    """Return a value that a spreadsheet will show and not run."""
    return f"'{value}" if value.startswith(_FORMULA_STARTS) else value


def _already_exists(path: Path) -> ExportError:
    """Return the error for a file that would be overwritten."""
    return ExportError(f"The file for the results already exists: {path}")


def _cannot_save(path: Path, reason: str | None) -> ExportError:
    """Return the error for a file that cannot be written."""
    return ExportError(f"Cannot save the results to {path}: {reason}")
