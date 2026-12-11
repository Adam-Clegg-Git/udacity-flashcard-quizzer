"""Tests for saving the results of a quiz."""

import csv
from pathlib import Path
from typing import Any

import pytest

from utils.exporter import ExportError, check_can_export, export_results
from utils.models import Flashcard
from utils.quiz_engine import AnswerRecord

DNS = Flashcard("DNS", "Domain Name System")


@pytest.fixture
def results(tmp_path: Path) -> Path:
    """Return where to save results. The file does not exist yet."""
    return tmp_path / "results.csv"


def rows(path: Path) -> list[list[str]]:
    """Return the rows of a CSV file."""
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.reader(file))


# Saving


def test_export_saves_a_row_for_each_answer_in_order(results: Path) -> None:
    export_results(results, [AnswerRecord(DNS, False), AnswerRecord(DNS, True)])

    assert rows(results) == [
        ["Front", "Back", "Result"],
        ["DNS", "Domain Name System", "incorrect"],
        ["DNS", "Domain Name System", "correct"],
    ]


def test_export_keeps_commas_quotes_and_line_breaks(results: Path) -> None:
    card = Flashcard('Say "hi",\nplease', "hi, there")

    export_results(results, [AnswerRecord(card, True)])

    assert rows(results)[1] == ['Say "hi",\nplease', "hi, there", "correct"]


def test_export_tells_excel_that_it_is_utf8(results: Path) -> None:
    export_results(results, [AnswerRecord(Flashcard("caf\u00e9", "shop"), True)])

    assert results.read_bytes().startswith(b"\xef\xbb\xbfFront")
    assert rows(results)[1][0] == "caf\u00e9"


@pytest.mark.parametrize("start", list("=+-@"))
def test_export_stops_a_card_running_as_a_formula(results: Path, start: str) -> None:
    card = Flashcard(f"{start}1+1", f"{start}2+2")

    export_results(results, [AnswerRecord(card, True)])

    assert rows(results)[1] == [f"'{start}1+1", f"'{start}2+2", "correct"]


def test_export_never_overwrites_a_file(results: Path) -> None:
    results.write_text("precious", encoding="utf-8")

    with pytest.raises(ExportError, match="already exists.*results.csv"):
        export_results(results, [AnswerRecord(DNS, True)])
    assert results.read_text(encoding="utf-8") == "precious"


def test_export_reports_a_file_it_cannot_create(tmp_path: Path) -> None:
    with pytest.raises(ExportError, match="Cannot save the results"):
        export_results(tmp_path / "missing" / "results.csv", [])


def test_export_reports_a_path_through_a_file(results: Path) -> None:
    results.touch()

    with pytest.raises(ExportError, match="Cannot save the results"):
        export_results(results / "results.csv", [])


def test_export_that_fails_part_way_leaves_no_file(
    results: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class FullDisk:
        """A CSV writer with nowhere to write."""

        def __init__(self, file: Any) -> None:
            pass

        def writerow(self, row: list[str]) -> None:
            raise OSError(28, "No space left on device")

    monkeypatch.setattr("utils.exporter.csv.writer", FullDisk)
    with pytest.raises(ExportError, match="No space left on device"):
        export_results(results, [AnswerRecord(DNS, True)])
    assert not results.exists()


# Checking before the quiz


def test_check_accepts_a_new_file_and_does_not_create_it(results: Path) -> None:
    check_can_export(results)

    assert not results.exists()


def test_check_rejects_a_file_that_exists(results: Path) -> None:
    results.touch()

    with pytest.raises(ExportError, match="already exists.*results.csv"):
        check_can_export(results)


def test_check_rejects_a_link_to_nothing(results: Path) -> None:
    """Opening it would fail, although the file it points to does not exist."""
    results.symlink_to(results.parent / "nothing")

    with pytest.raises(ExportError, match="already exists"):
        check_can_export(results)


def test_check_rejects_a_folder_that_does_not_exist(tmp_path: Path) -> None:
    with pytest.raises(ExportError, match="no folder.*missing"):
        check_can_export(tmp_path / "missing" / "results.csv")


def test_check_rejects_a_folder_it_cannot_write_to(
    results: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("utils.exporter.os.access", lambda path, mode: False)

    with pytest.raises(ExportError, match="Cannot save the results.*not allowed"):
        check_can_export(results)


def test_check_rejects_a_name_that_is_too_long(tmp_path: Path) -> None:
    with pytest.raises(ExportError, match="Cannot save the results.*too long"):
        check_can_export(tmp_path / ("x" * 300))


def test_check_rejects_a_path_through_a_file(results: Path) -> None:
    results.touch()

    with pytest.raises(ExportError, match="Cannot save the results"):
        check_can_export(results / "results.csv")
