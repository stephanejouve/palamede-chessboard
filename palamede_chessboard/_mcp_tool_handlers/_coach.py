"""Handlers of the coach tools (#265) : exercises, progress and reports.

Closed by default, tool by tool : identity comes from the Bearer token only
(no ``player`` argument), like ``_repertoire`` (#407) and the HTTP
``/api/coach/*`` endpoints (#95). Solutions stay hidden before an exercise
is solved, and game reports stay restricted to the game's players and
arbiter.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path

from palamede_chessboard import refusals
from palamede_chessboard._mcp_tool_handlers._players import _token_player
from palamede_chessboard.coach import play, progress
from palamede_chessboard.coach.store import EXERCISE_STATES, CoachStoreError, read_exercises
from palamede_chessboard.players import registry

log = logging.getLogger(__name__)

MAX_ANSWER_SQUARES = 16
REGISTRY_UNREADABLE = "Registre des joueurs illisible"
_STATUS_CODES = {
    403: "FORBIDDEN",
    409: "EXERCISE_CONFLICT",
    422: "INVALID_SQUARES",
    503: "EXERCISE_UNAVAILABLE",
}


def _caller(games_dir: Path) -> tuple[str | None, dict | None]:
    """The token's player, or the error payload to answer instead."""
    try:
        who, _kind = _token_player(games_dir)
    except registry.RegistryError:
        return None, {
            "status": "error",
            "code": "REGISTRY_UNREADABLE",
            "reason": REGISTRY_UNREADABLE,
        }
    if who is None:
        return None, {
            "status": "error",
            "code": "UNAUTHENTICATED",
            "reason": refusals.refusal_text("UNAUTHENTICATED"),
        }
    return who, None


def _store_error(exc: CoachStoreError) -> dict:
    log.warning("coach mcp : %s", exc)
    return {
        "status": "error",
        "code": "COACH_STORE_UNREADABLE",
        "reason": play.STORE_UNREADABLE,
    }


def _exercise_error(exc: play.ExerciseError, *, not_found_code: str = "EXERCISE_NOT_FOUND") -> dict:
    code = not_found_code if exc.status == 404 else _STATUS_CODES.get(exc.status, "EXERCISE_ERROR")
    return {"status": "error", "code": code, "reason": exc.message}


async def _handle_chess_coach_exercises(arguments: dict, games_dir: Path) -> dict:
    who, refused = _caller(games_dir)
    if refused or who is None:
        return refused or {}
    state = arguments.get("state")
    if state is not None and (not isinstance(state, str) or state not in EXERCISE_STATES):
        return {
            "status": "error",
            "code": "INVALID_STATE",
            "reason": f"state : l'un de {', '.join(EXERCISE_STATES)}",
        }
    try:
        mine = read_exercises(games_dir, who)
    except CoachStoreError as exc:
        return _store_error(exc)
    if state is not None:
        mine = [e for e in mine if e.get("state") == state]
    return {"status": "ok", "player": who, "exercises": [play.public_view(e) for e in mine]}


async def _handle_chess_coach_start(arguments: dict, games_dir: Path) -> dict:
    who, refused = _caller(games_dir)
    if refused or who is None:
        return refused or {}
    exercise_id = arguments.get("exercise_id")
    if not isinstance(exercise_id, str) or not exercise_id:
        return {"status": "error", "code": "EXERCISE_NOT_FOUND", "reason": "Exercice inconnu"}
    try:
        started = play.start(games_dir, who, exercise_id)
    except play.ExerciseError as exc:
        return _exercise_error(exc)
    except CoachStoreError as exc:
        return _store_error(exc)
    return {"status": "ok", **started}


async def _handle_chess_coach_answer(arguments: dict, games_dir: Path) -> dict:
    who, refused = _caller(games_dir)
    if refused or who is None:
        return refused or {}
    exercise_id = arguments.get("exercise_id")
    if not isinstance(exercise_id, str) or not exercise_id:
        return {"status": "error", "code": "EXERCISE_NOT_FOUND", "reason": "Exercice inconnu"}
    squares = arguments.get("squares")
    if (
        not isinstance(squares, list)
        or len(squares) > MAX_ANSWER_SQUARES
        or not all(isinstance(s, str) for s in squares)
    ):
        return {
            "status": "error",
            "code": "INVALID_SQUARES",
            "reason": f"squares : liste d'au plus {MAX_ANSWER_SQUARES} cases (a1 à h8)",
        }
    try:
        exercise = play.answer(games_dir, who, exercise_id, squares)
    except play.ExerciseError as exc:
        return _exercise_error(exc)
    except CoachStoreError as exc:
        return _store_error(exc)
    return {"status": "ok", "exercise": exercise}


async def _handle_chess_coach_progress(arguments: dict, games_dir: Path) -> dict:
    who, refused = _caller(games_dir)
    if refused or who is None:
        return refused or {}
    try:
        summary = progress.progress(games_dir, who, datetime.now(UTC))
    except CoachStoreError as exc:
        return _store_error(exc)
    return {"status": "ok", **summary}


async def _handle_chess_coach_report(arguments: dict, games_dir: Path) -> dict:
    who, refused = _caller(games_dir)
    if refused or who is None:
        return refused or {}
    game_id = arguments.get("game_id")
    if not isinstance(game_id, str) or not game_id:
        return {"status": "error", "code": "CHESSBOARD_ERROR", "reason": "game_id requis"}
    try:
        report = play.report_for_player(games_dir, who, game_id)
    except play.ExerciseError as exc:
        return _exercise_error(exc, not_found_code="REPORT_NOT_FOUND")
    return {**report, "status": "ok"}
