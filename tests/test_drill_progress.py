"""Mastery of the trained passages (#376, step 3, PR 2) : 3 successes in a
row, on different days ; a failure sets the series back to zero."""

from __future__ import annotations

import json
import stat
from datetime import date, timedelta
from pathlib import Path

import pytest

from palamede_chessboard import drill_progress, imports
from palamede_chessboard.drill_progress import Passage
from tests.test_imports import LICHESS_PGN

GAME = "import.lichess.AbCd1234"
WHITE = Passage("white", 0, 7)
DAY1 = date(2026, 12, 20)


@pytest.fixture
def games_dir(tmp_path: Path) -> Path:
    imports.store(tmp_path, "stephane", LICHESS_PGN)
    return tmp_path


def _attempt(games_dir: Path, day: date, *, failed: bool = False, passage: Passage = WHITE) -> dict:
    drill_progress.begin(games_dir, "stephane", GAME, passage)
    if failed:
        drill_progress.miss(games_dir, "stephane", GAME, passage)
    return drill_progress.finish(games_dir, "stephane", GAME, passage, day=day)


def _day(n: int) -> date:
    return DAY1 + timedelta(days=n)


def test_three_successes_on_three_days_master_the_passage(games_dir: Path) -> None:
    assert _attempt(games_dir, _day(0))["outcome"] == "counted"
    assert _attempt(games_dir, _day(1))["outcome"] == "counted"
    third = _attempt(games_dir, _day(2))
    assert third["outcome"] == "mastered"
    assert third["mastered"] is True and third["mastered_on"] == "2026-12-22"
    assert third["streak"] == 3 and third["needed"] == 3
    assert third["attempts"] == 3 and third["successes"] == 3


def test_a_second_success_the_same_day_counts_once(games_dir: Path) -> None:
    _attempt(games_dir, _day(0))
    again = _attempt(games_dir, _day(0))
    assert again["outcome"] == "same_day"
    assert again["streak"] == 1 and again["successes"] == 2 and again["attempts"] == 2
    _attempt(games_dir, _day(1))
    assert _attempt(games_dir, _day(1))["streak"] == 2  # three days are needed, not three wins


def test_days_need_not_follow_each_other(games_dir: Path) -> None:
    _attempt(games_dir, _day(0))
    _attempt(games_dir, _day(5))
    assert _attempt(games_dir, _day(30))["outcome"] == "mastered"


def test_a_failure_sets_the_series_back_to_zero(games_dir: Path) -> None:
    _attempt(games_dir, _day(0))
    _attempt(games_dir, _day(1))
    failed = _attempt(games_dir, _day(2), failed=True)
    assert failed["outcome"] == "reset"
    assert failed["streak"] == 0 and failed["streak_day"] is None
    assert failed["attempts"] == 3 and failed["successes"] == 2 and failed["last"] == "2026-12-22"
    assert _attempt(games_dir, _day(2))["streak"] == 1  # the same day, after a failure : it counts


def test_a_failure_after_mastery_takes_it_back(games_dir: Path) -> None:
    for n in range(3):
        _attempt(games_dir, _day(n))
    lost = _attempt(games_dir, _day(3), failed=True)
    assert lost["mastered"] is False and lost["mastered_on"] is None
    # Successes past mastery keep it, without a second « mastered ».
    for n in range(4, 7):
        _attempt(games_dir, _day(n))
    kept = _attempt(games_dir, _day(7))
    assert kept["outcome"] == "counted" and kept["mastered_on"] == "2026-12-26"


def test_an_attempt_the_server_did_not_see_start_is_not_counted(games_dir: Path) -> None:
    got = drill_progress.finish(games_dir, "stephane", GAME, WHITE, day=_day(0))
    assert got["outcome"] == "untracked" and got["attempts"] == 0 and got["streak"] == 0
    _attempt(games_dir, _day(0))
    # Its end, played twice : the second end has no attempt left.
    again = drill_progress.finish(games_dir, "stephane", GAME, WHITE, day=_day(1))
    assert again["outcome"] == "untracked" and again["streak"] == 1


def test_a_restart_drops_the_failed_attempt_left_open(games_dir: Path) -> None:
    drill_progress.begin(games_dir, "stephane", GAME, WHITE)
    drill_progress.miss(games_dir, "stephane", GAME, WHITE)
    assert _attempt(games_dir, _day(0))["outcome"] == "counted"


def test_each_passage_and_side_has_its_own_series(games_dir: Path) -> None:
    black = Passage("black", 0, 7)
    short = Passage("white", 0, 3)
    _attempt(games_dir, _day(0))
    _attempt(games_dir, _day(0), passage=black, failed=True)
    _attempt(games_dir, _day(0), passage=short)
    listed = drill_progress.passages(games_dir, "stephane", GAME)
    assert [(p["side"], p["start"], p["end"], p["streak"]) for p in listed] == [
        ("white", 0, 3, 1),
        ("black", 0, 7, 0),
        ("white", 0, 7, 1),
    ]
    assert all("attempt" not in p for p in listed)


def test_nothing_trained_lists_nothing(games_dir: Path) -> None:
    assert drill_progress.passages(games_dir, "stephane", GAME) == []


def test_the_number_of_passages_is_capped(games_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(drill_progress, "MAX_PASSAGES", 2)
    drill_progress.begin(games_dir, "stephane", GAME, Passage("white", 0, 3))
    drill_progress.begin(games_dir, "stephane", GAME, Passage("white", 0, 5))
    with pytest.raises(drill_progress.TooManyPassages, match="Trop de passages suivis"):
        drill_progress.begin(games_dir, "stephane", GAME, WHITE)
    # A passage already followed goes on.
    drill_progress.begin(games_dir, "stephane", GAME, Passage("white", 0, 3))
    assert len(drill_progress.passages(games_dir, "stephane", GAME)) == 2


def test_stored_private_next_to_nobody_else(games_dir: Path) -> None:
    _attempt(games_dir, _day(0))
    path = games_dir / "drills" / "stephane" / f"{GAME}.json"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700
    assert list(json.loads(path.read_text())["passages"]) == ["white:0-7"]


def test_forget_removes_the_game_s_progress(games_dir: Path) -> None:
    drill_progress.forget(games_dir, "stephane", GAME)  # nothing yet : no error
    _attempt(games_dir, _day(0))
    drill_progress.forget(games_dir, "stephane", GAME)
    assert drill_progress.passages(games_dir, "stephane", GAME) == []


@pytest.mark.parametrize("game_id", ["../x", ".hidden", "a/b"])
def test_an_id_that_is_no_file_name_stays_out(games_dir: Path, game_id: str) -> None:
    with pytest.raises(imports.NotFound):
        drill_progress.passages(games_dir, "stephane", game_id)


def test_today_is_the_players_calendar_day(monkeypatch: pytest.MonkeyPatch) -> None:
    # 23:30 UTC on 20/12 is already 21/12 in Paris.
    class Clock:
        @staticmethod
        def now(tz=None):
            from datetime import UTC, datetime

            return datetime(2026, 12, 20, 23, 30, tzinfo=UTC).astimezone(tz)

    monkeypatch.setattr(drill_progress, "datetime", Clock)
    assert drill_progress.today() == date(2026, 12, 21)


def test_the_end_of_an_unknown_passage_stores_nothing_even_at_the_cap(
    games_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Review Admin #384 : past the cap, the end of a passage never begun (a
    # restart mid-passage) said 422 on a right move ; it is now untracked.
    monkeypatch.setattr(drill_progress, "MAX_PASSAGES", 1)
    drill_progress.begin(games_dir, "stephane", GAME, Passage("white", 0, 3))
    got = drill_progress.finish(games_dir, "stephane", GAME, WHITE, day=_day(0))
    assert got["outcome"] == "untracked" and got["streak"] == 0 and got["attempts"] == 0
    assert [p["end"] for p in drill_progress.passages(games_dir, "stephane", GAME)] == [3]
