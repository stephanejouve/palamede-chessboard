"""Mastery of the passages trained on an imported game (#376, step 3, PR 2).

The training itself is stateless (:mod:`palamede_chessboard.drill`) : here
the server keeps, per player and per imported game, what became of each
passage. A passage is a side and ``[start, end)`` in plies.

* **An attempt** opens when the passage starts, is marked failed by any
  wrong move, and is closed when the passage is over. An attempt the
  server did not see start is not counted : the verdict is the server's,
  not a claim of the client.
* **Mastered** after :data:`MASTERY` successes in a row (no wrong move) on
  different days (owner). A second success on the same day does not count
  twice ; a failed attempt sets the series back to zero, mastery included :
  « maîtrisé » says where the player is now, not where they once were.
* **A day** is a calendar day in :data:`TIMEZONE`, the players' : a passage
  done at 23:30 and again at 00:30 counts on two days.
* Stored in ``<games_dir>/drills/<player_id>/<game_id>.json``, ``0600`` in
  ``0700`` directories, written atomically under a lock ; removed with the
  imported game. At most :data:`MAX_PASSAGES` passages per game : the file
  stays small whatever a client sends.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from palamede_chessboard import _atomic, imports

log = logging.getLogger(__name__)

DIRNAME = "drills"
MASTERY = 3
MAX_PASSAGES = 200
TIMEZONE = "Europe/Paris"
FILE_MODE = 0o600
DIR_MODE = 0o700


class TooManyPassages(ValueError):
    """A new passage beyond :data:`MAX_PASSAGES` ; the message is for the player."""


@dataclass(frozen=True)
class Passage:
    """A side and ``[start, end)`` of a game, already checked by :func:`drill.passage`."""

    side: str
    start: int
    end: int

    @property
    def key(self) -> str:
        return f"{self.side}:{self.start}-{self.end}"


def today() -> date:
    """Today in :data:`TIMEZONE` ; UTC if the system has no time zone data."""
    try:
        return datetime.now(ZoneInfo(TIMEZONE)).date()
    except ZoneInfoNotFoundError:
        log.warning("drill_progress : no time zone data for %s, days counted in UTC", TIMEZONE)
        return datetime.now(UTC).date()


def path_of(games_dir: Path, player_id: str, game_id: str) -> Path:
    """The progress file of an import ; same checks as the import's own path."""
    pgn = imports.path_of(games_dir, player_id, game_id)  # validates both ids
    return games_dir / DIRNAME / pgn.parent.name / f"{game_id}.json"


def _read(path: Path) -> dict[str, dict]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    return data.get("passages", {})


@contextmanager
def _updating(games_dir: Path, player_id: str, game_id: str) -> Iterator[dict[str, dict]]:
    """The passages of the game, written back when the block ends without error."""
    path = path_of(games_dir, player_id, game_id)
    path.parent.mkdir(mode=DIR_MODE, parents=True, exist_ok=True)
    with _atomic.locked(path):
        passages = _read(path)
        yield passages
        _atomic.write_json(path, {"passages": passages}, mode=FILE_MODE)


def _blank(passage: Passage) -> dict:
    """A passage never trained : no attempt, no series."""
    return {
        "side": passage.side,
        "start": passage.start,
        "end": passage.end,
        "streak": 0,
        "streak_day": None,
        "mastered_on": None,
        "attempts": 0,
        "successes": 0,
        "last": None,
        "attempt": None,
    }


def _record(passages: dict[str, dict], passage: Passage) -> dict:
    """The passage's record, created empty ; :class:`TooManyPassages` past the cap."""
    record = passages.get(passage.key)
    if record is None:
        if len(passages) >= MAX_PASSAGES:
            raise TooManyPassages(
                f"Trop de passages suivis sur cette partie ({MAX_PASSAGES}) : "
                "reprenez un passage déjà travaillé"
            )
        record = _blank(passage)
        passages[passage.key] = record
    return record


def view(record: dict) -> dict:
    """What the player sees of a passage : the record without the open attempt."""
    shown = {k: v for k, v in record.items() if k != "attempt"}
    return {**shown, "mastered": record["mastered_on"] is not None, "needed": MASTERY}


def begin(games_dir: Path, player_id: str, game_id: str, passage: Passage) -> None:
    """The passage starts : a new attempt, clean (a previous one left open is dropped)."""
    with _updating(games_dir, player_id, game_id) as passages:
        _record(passages, passage)["attempt"] = {"failed": False}


def miss(games_dir: Path, player_id: str, game_id: str, passage: Passage) -> None:
    """A wrong move : the attempt is failed, whatever comes next."""
    with _updating(games_dir, player_id, game_id) as passages:
        _record(passages, passage)["attempt"] = {"failed": True}


def _close(record: dict, attempt: dict, day: str) -> str:
    """Count a closed attempt ; what it did to the series."""
    record["attempts"] += 1
    record["last"] = day
    if attempt["failed"]:
        record.update(streak=0, streak_day=None, mastered_on=None)
        return "reset"
    record["successes"] += 1
    if record["streak_day"] == day:
        return "same_day"
    record["streak"] += 1
    record["streak_day"] = day
    if record["streak"] >= MASTERY and record["mastered_on"] is None:
        record["mastered_on"] = day
        return "mastered"
    return "counted"


def finish(
    games_dir: Path, player_id: str, game_id: str, passage: Passage, *, day: date | None = None
) -> dict:
    """The passage is over : count the attempt, the passage's :func:`view` and ``outcome``.

    ``outcome`` : ``counted`` (one more day in the series), ``same_day`` (a
    success already counted today), ``mastered`` (the series reaches
    :data:`MASTERY`), ``reset`` (failed : back to zero) or ``untracked``
    (no attempt opened : nothing counted).
    """
    with _updating(games_dir, player_id, game_id) as passages:
        record = passages.get(passage.key)
        if record is None:  # never begun here : nothing to count, nothing to store
            return {**view(_blank(passage)), "outcome": "untracked"}
        attempt = record["attempt"]
        record["attempt"] = None
        if attempt is None:
            outcome = "untracked"
        else:
            outcome = _close(record, attempt, (day or today()).isoformat())
        return {**view(record), "outcome": outcome}


def passages(games_dir: Path, player_id: str, game_id: str) -> list[dict]:
    """The passages trained on the game, by start, end, then side."""
    records = _read(path_of(games_dir, player_id, game_id)).values()
    return [view(r) for r in sorted(records, key=lambda r: (r["start"], r["end"], r["side"]))]


def forget(games_dir: Path, player_id: str, game_id: str) -> None:
    """Remove the game's progress (the import is deleted) ; nothing to do if none."""
    path = path_of(games_dir, player_id, game_id)
    if not path.parent.is_dir():
        return
    with _atomic.locked(path):
        if path.exists():
            path.unlink()
            _atomic.fsync_dir(path.parent)
