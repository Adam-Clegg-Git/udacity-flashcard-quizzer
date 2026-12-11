"""Tests for the progress saved between sessions."""

import json
from pathlib import Path
from typing import Any

import pytest

from utils.history import CardProgress, HistoryError, ProgressHistory
from utils.models import Flashcard
from utils.quiz_engine import AnswerRecord

DNS = Flashcard("DNS", "Domain Name System")
SSH = Flashcard("SSH", "Secure Shell")
DNS_RIGHT, DNS_WRONG = AnswerRecord(DNS, True), AnswerRecord(DNS, False)
SSH_RIGHT = AnswerRecord(SSH, True)
NETWORKS, SECURITY = Path("decks/networks.json"), Path("decks/security.json")


@pytest.fixture
def saved(tmp_path: Path) -> Path:
    """Return where to save progress. The file does not exist yet."""
    return tmp_path / "progress.json"


# Counting


def test_record_counts_every_answer_and_every_miss() -> None:
    history = ProgressHistory()
    history.record(NETWORKS, [DNS_WRONG, DNS_RIGHT, SSH_RIGHT])

    assert history.progress(NETWORKS) == {
        "DNS": CardProgress(attempts=2, misses=1),
        "SSH": CardProgress(attempts=1, misses=0),
    }


def test_record_adds_to_earlier_sessions() -> None:
    history = ProgressHistory()
    history.record(NETWORKS, [DNS_WRONG])
    history.record(NETWORKS, [DNS_WRONG, DNS_RIGHT])

    assert history.progress(NETWORKS) == {"DNS": CardProgress(attempts=3, misses=2)}


def test_miss_rates_are_the_share_of_answers_that_were_wrong() -> None:
    history = ProgressHistory()
    history.record(NETWORKS, [DNS_WRONG, DNS_RIGHT, DNS_RIGHT, DNS_RIGHT, SSH_RIGHT])

    assert history.miss_rates(NETWORKS) == {"DNS": 0.25, "SSH": 0.0}


def test_a_card_never_asked_has_a_miss_rate_of_zero() -> None:
    assert CardProgress().miss_rate == 0.0


# Keeping decks apart


def test_decks_holding_the_same_card_do_not_mix() -> None:
    history = ProgressHistory()
    history.record(NETWORKS, [DNS_WRONG])
    history.record(SECURITY, [DNS_RIGHT])

    assert history.miss_rates(NETWORKS) == {"DNS": 1.0}
    assert history.miss_rates(SECURITY) == {"DNS": 0.0}


def test_a_deck_never_played_has_no_progress() -> None:
    history = ProgressHistory()

    assert history.progress(NETWORKS) == {}
    assert history.miss_rates(NETWORKS) == {}


def test_a_deck_is_the_same_however_its_path_is_written() -> None:
    history = ProgressHistory()
    history.record(NETWORKS, [DNS_WRONG])

    assert history.miss_rates(NETWORKS.absolute()) == {"DNS": 1.0}
    assert history.miss_rates(Path("decks/../decks/networks.json")) == {"DNS": 1.0}


# Saving


def test_saved_progress_can_be_loaded_again(saved: Path) -> None:
    history = ProgressHistory()
    history.record(NETWORKS, [DNS_WRONG, SSH_RIGHT])
    history.record(SECURITY, [AnswerRecord(Flashcard("caf\u00e9", "coffee"), True)])
    history.save(saved)

    loaded = ProgressHistory.load(saved)

    assert loaded.progress(NETWORKS) == history.progress(NETWORKS)
    assert loaded.progress(SECURITY) == history.progress(SECURITY)


def test_save_replaces_the_old_file_and_leaves_no_other(saved: Path) -> None:
    saved.write_text("old", encoding="utf-8")

    ProgressHistory().save(saved)

    assert json.loads(saved.read_text(encoding="utf-8")) == {"decks": {}}
    assert list(saved.parent.iterdir()) == [saved]


@pytest.mark.parametrize("step", ["json.dump", "os.replace"])
def test_a_save_that_fails_part_way_keeps_the_old_file(
    saved: Path, monkeypatch: pytest.MonkeyPatch, step: str
) -> None:
    saved.write_text("old", encoding="utf-8")

    def fail(*args: Any, **kwargs: Any) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(f"utils.history.{step}", fail)
    with pytest.raises(HistoryError, match="could not be saved.*No space left"):
        ProgressHistory().save(saved)

    assert saved.read_text(encoding="utf-8") == "old"
    assert list(saved.parent.iterdir()) == [saved]


def test_save_to_a_folder_that_does_not_exist_is_reported(tmp_path: Path) -> None:
    with pytest.raises(HistoryError, match="could not be saved"):
        ProgressHistory().save(tmp_path / "missing" / "progress.json")


# Loading


def test_load_gives_no_progress_if_there_is_no_file(saved: Path) -> None:
    assert ProgressHistory.load(saved).progress(NETWORKS) == {}


def test_load_reports_a_file_it_cannot_read(tmp_path: Path) -> None:
    with pytest.raises(HistoryError, match="could not be read"):
        ProgressHistory.load(tmp_path)


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"not json",
        b"\xff\xfe",
        b"[" * 200_000,
        b"[]",
        b"{}",
        b'{"decks": []}',
        b'{"decks": {"deck": []}}',
        b'{"decks": {"deck": {"DNS": 1}}}',
        b'{"decks": {"deck": {"DNS": {"attempts": 1}}}}',
        b'{"decks": {"deck": {"DNS": {"misses": 1}}}}',
        b'{"decks": {"deck": {"DNS": {"attempts": "2", "misses": 1}}}}',
        b'{"decks": {"deck": {"DNS": {"attempts": 2, "misses": "1"}}}}',
        b'{"decks": {"deck": {"DNS": {"attempts": 2.0, "misses": 1}}}}',
        b'{"decks": {"deck": {"DNS": {"attempts": true, "misses": 0}}}}',
        b'{"decks": {"deck": {"DNS": {"attempts": 1, "misses": true}}}}',
        b'{"decks": {"deck": {"DNS": {"attempts": 1, "misses": 2}}}}',
        b'{"decks": {"deck": {"DNS": {"attempts": 1, "misses": -1}}}}',
        b'{"decks": {"deck": {"DNS": {"attempts": 0, "misses": 0}}}}',
    ],
    ids=lambda content: ascii(content[:58]),
)
def test_load_reports_a_damaged_file(saved: Path, content: bytes) -> None:
    saved.write_bytes(content)

    with pytest.raises(HistoryError, match="damaged.*progress.json"):
        ProgressHistory.load(saved)
