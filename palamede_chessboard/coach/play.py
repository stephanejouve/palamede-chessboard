"""Exercises played as games (#95) : start, judge, answer, never the solution.

An exercise is played in an unrated game ``exo.<player>.<stamp>-<hex>``
from its position, the player against the ``coach``. Only the viewer
creates and plays them, under a player's token : the prefix is reserved
at every game creation, and the MCP refuses to change these games while
it does not authenticate (Admin, #95). The older ``exo-…`` games (with a
dash) are ordinary games and stay so.

* ``find_move`` — the right move is played and ends the game, won. Any
  other is refused (409) and not played ; the exercise is ``failed``
  from the first wrong try, and the player may try again in the same
  game. A mate slower than the solution says so (Leader, #95).
* ``attacked`` — answered with the squares (:func:`answer`), not a move.

No engine here : the solution was computed when the exercise was drawn.
It is never in a game, and an exercise shows it only once ``solved``
(:func:`public_view`) : a live game that reaches the position would
otherwise read it around the engine guard (Admin, #95). For the same
reason an exercise is an oracle — a 409 or a 200 tells the engine's
move — so start, the move and the answer are refused while a live game,
not an exercise, went through its position, opening and mirror
included ; each refusal is in the engine log (review Admin #204).

Locks : the player's start lock, then a game's lock, then the player's
store, never the other way.
"""

from __future__ import annotations

import secrets
from datetime import UTC, datetime
from pathlib import Path

import chess

from palamede_chessboard import refusals
from palamede_chessboard._atomic import locked
from palamede_chessboard.chess_arbiter import validate_san_strict
from palamede_chessboard.chess_engine_guard import (
    live_game_through,
    log_engine_call,
)
from palamede_chessboard.chessboard_state import (
    GameAlreadyExistsError,
    GameMetadata,
    GameNotFoundError,
    GameState,
    IllegalMoveError,
    TimeControl,
)
from palamede_chessboard.clock_moves import game_lock
from palamede_chessboard.coach import CALLER
from palamede_chessboard.coach.store import read_exercises, read_report, update_exercise
from palamede_chessboard.paths import EXERCISE_PREFIX, _commentary_path, _pgn_path
from palamede_chessboard.players import registry

EXO_PREFIX = EXERCISE_PREFIX
EVENT = "Exercice"
#: The other side of an exercise game, never rated : a name no account can
#: carry (a space), so no token ever acts for it in someone's exercise.
OPPONENT = "Coach Palamède"
SOLVED_NOTE = "exercice réussi"
ABANDONED_NOTE = "exercice abandonné"
NOT_THE_MOVE = "Ce n'est pas le coup"
FASTER_MATE = "Il y a plus rapide : un mat en moins de coups"
POSITION_IN_PLAY = "Exercice indisponible : une partie en cours passe par cette position"
STORE_UNREADABLE = "Exercices illisibles : rien n'est changé"
REPORT_FORBIDDEN = "Rapport réservé aux joueurs et à l'arbitre de la partie"
REPORT_NOT_FOUND = "Pas encore de rapport pour cette partie"
#: How a refused exercise appears in the engine log.
LOG_TOOL = "coach_exercise"
#: Tools that change a game : refused on ``exo.*`` by the MCP (Admin, #95).
MCP_REFUSED_TOOLS = frozenset(
    {
        "chess_play_move",
        "chess_resign",
        "chess_offer_draw",
        "chess_agree_draw",
        "chess_decline_draw",
    }
)
#: What only a solved exercise shows.
SOLUTION_FIELDS = ("solution_uci", "solution_san", "solution_squares", "slower_mates")
_ID_ATTEMPTS = 5


class ExerciseError(Exception):
    """A refusal the viewer turns into ``status`` with ``message``."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


def public_view(exercise: dict) -> dict:
    """The exercise as its player may read it : no solution before it is solved."""
    if exercise.get("state") == "solved":
        return dict(exercise)
    return {k: v for k, v in exercise.items() if k not in SOLUTION_FIELDS}


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _player_side(state: GameState, player_id: str) -> str:
    return "white" if state.metadata.white == player_id else "black"


def _finish(state: GameState, winner: str, note: str) -> None:
    state.metadata.result = "1-0" if winner == "white" else "0-1"
    state.metadata.termination = "normal"
    state.metadata.termination_note = note
    state.metadata.draw_offer = None
    state.save()


def _exercise_of_game(games_dir: Path, player_id: str, game_id: str) -> dict:
    for exercise in read_exercises(games_dir, player_id):
        if game_id in exercise.get("game_ids", []):
            return exercise
    raise ExerciseError(404, "Aucun exercice de ce joueur pour cette partie")


def _attempt(exercise_id: str, games_dir: Path, player_id: str, entry: dict, ok: bool) -> dict:
    """Record an attempt ; ``solved`` only if none failed in that game."""

    def change(exercise: dict) -> None:
        exercise.setdefault("attempts", []).append({**entry, "ok": ok, "at": _now()})
        in_game = [a for a in exercise["attempts"] if a.get("game_id") == entry["game_id"]]
        exercise["state"] = "solved" if all(a["ok"] for a in in_game) else "failed"

    return update_exercise(games_dir, player_id, exercise_id, change)


def record_abandon(games_dir: Path, player_id: str, game_id: str) -> None:
    """Count an abandoned game apart : an attempt that leaves ``state`` as it was.

    A game no exercise of ``player_id`` holds records nothing.
    """
    try:
        exercise = _exercise_of_game(games_dir, player_id, game_id)
    except ExerciseError:
        return
    entry = {"game_id": game_id, "abandoned": True, "ok": False, "at": _now()}
    update_exercise(
        games_dir, player_id, exercise["id"], lambda e: e.setdefault("attempts", []).append(entry)
    )


def _refuse_if_in_play(games_dir: Path, exercise: dict, action: str) -> None:
    """409 while a live game went through the exercise's position, logged."""
    fen = exercise["fen"]
    match = live_game_through(fen, games_dir)
    if match is None:
        return
    decision = {
        "allowed": False,
        "matched_game_id": match,
        "reason": f"exercise {exercise['id']} : its position is in a game in progress",
    }
    extra = {"exercise_id": exercise["id"], "action": action}
    log_engine_call(tool=LOG_TOOL, decision=decision, fen=fen, caller=CALLER, extra=extra)
    raise ExerciseError(409, POSITION_IN_PLAY)


def _is_untouched(state: GameState, exercise: dict | None) -> bool:
    """Open, without a move, and no attempt of ``exercise`` in this game."""
    if state.metadata.result != "*" or state.san_history:
        return False
    game_id = state.metadata.game_id
    attempts = (exercise or {}).get("attempts", [])
    return not any(a.get("game_id") == game_id for a in attempts)


def _drop_untouched(games_dir: Path, player_id: str, game_id: str, exercise: dict | None) -> None:
    """Remove a game only looked at : its PGN, its commentary, its id in the exercise.

    Nothing was played nor tried in it, so nothing is lost : starting the
    exercise again opens the same position (owner, 14/11, #350).
    """
    for path in (_pgn_path(games_dir, game_id), _commentary_path(games_dir, game_id)):
        path.unlink(missing_ok=True)
    if exercise is None:
        return

    def forget(e: dict) -> None:
        e["game_ids"] = [g for g in e.get("game_ids", []) if g != game_id]

    update_exercise(games_dir, player_id, exercise["id"], forget)


def _close_open_games(games_dir: Path, player_id: str) -> None:
    """One exercise at a time : an open one is closed, never left open.

    A game with a move or a try is abandoned, and counted apart (#95). An
    untouched one was only looked at : it is removed, without an abandon
    (#350, six exercises opened to find a position made six abandons).
    """
    for pgn in sorted(games_dir.glob(f"{EXO_PREFIX}{player_id}.*.pgn")):
        with game_lock(pgn.stem, games_dir):
            state = GameState.load(pgn.stem, games_dir=games_dir)
            if state.metadata.result != "*":
                continue
            try:
                exercise: dict | None = _exercise_of_game(games_dir, player_id, pgn.stem)
            except ExerciseError:
                exercise = None
            if _is_untouched(state, exercise):
                _drop_untouched(games_dir, player_id, pgn.stem, exercise)
                continue
            winner = "black" if _player_side(state, player_id) == "white" else "white"
            _finish(state, winner, ABANDONED_NOTE)
            record_abandon(games_dir, player_id, pgn.stem)


def _untouched_game(games_dir: Path, exercise: dict) -> str | None:
    """The exercise's last game if still open, without a move nor an attempt.

    Such a game is a new one : a second start returns it rather than
    abandoning it for a twin (#347, two games two seconds apart counted an
    abandon and hid the first try).
    """
    game_ids = exercise.get("game_ids") or []
    if not game_ids:
        return None
    try:
        state = GameState.load(game_ids[-1], games_dir=games_dir)
    except GameNotFoundError:
        return None
    return game_ids[-1] if _is_untouched(state, exercise) else None


def start(games_dir: Path, player_id: str, exercise_id: str) -> dict:
    """Open a game on the exercise's position ; ``{game_id, exercise}``.

    Under the player's start lock : two starts at once open one game.
    """
    # In the games directory, which always exists ; the registry's id (store).
    with locked(games_dir / f".coach-start.{registry.player_id_of(player_id)}"):
        return _start(games_dir, player_id, exercise_id)


def _start(games_dir: Path, player_id: str, exercise_id: str) -> dict:
    exercise = next(
        (e for e in read_exercises(games_dir, player_id) if e.get("id") == exercise_id), None
    )
    if exercise is None:
        raise ExerciseError(404, "Exercice inconnu")
    _refuse_if_in_play(games_dir, exercise, "start")
    untouched = _untouched_game(games_dir, exercise)
    if untouched is not None:
        return {"game_id": untouched, "exercise": public_view(exercise)}
    _close_open_games(games_dir, player_id)
    side = exercise["side"]
    white, black = (player_id, OPPONENT) if side == "white" else (OPPONENT, player_id)
    for _ in range(_ID_ATTEMPTS):
        stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
        metadata = GameMetadata(
            game_id=f"{EXO_PREFIX}{player_id}.{stamp}-{secrets.token_hex(2)}",
            event=EVENT,
            white=white,
            black=black,
            time_control=TimeControl(format="unrated"),
            rated=False,
        )
        try:
            state = GameState.create(metadata, games_dir=games_dir, starting_fen=exercise["fen"])
            break
        except GameAlreadyExistsError:
            continue
    else:
        raise ExerciseError(503, "Aucun identifiant de partie libre, réessayez")
    game_id = state.metadata.game_id
    exercise = update_exercise(
        games_dir, player_id, exercise_id, lambda e: e.setdefault("game_ids", []).append(game_id)
    )
    return {"game_id": game_id, "exercise": public_view(exercise)}


def play_move(state: GameState, player_id: str, move_san: str, games_dir: Path) -> dict:
    """Judge the move of ``player_id`` in an exercise game, under its lock.

    The right move is played and wins the game ; any other is refused,
    :class:`ExerciseError` 409, and the board is left as it was.
    """
    game_id = state.metadata.game_id
    if state.metadata.result != "*":
        raise ExerciseError(409, "Cet exercice est terminé")
    exercise = _exercise_of_game(games_dir, player_id, game_id)
    if exercise["kind"] != "find_move":
        raise ExerciseError(409, "Répondez en désignant les cases des pièces en prise")
    _refuse_if_in_play(games_dir, exercise, "move")
    try:
        uci = state.board.parse_san(move_san).uci()
    except ValueError as exc:
        raise IllegalMoveError(refusals.not_possible(refusals.french_san(move_san))) from exc
    entry = {"game_id": game_id, "move": uci}
    if uci != exercise["solution_uci"]:
        _attempt(exercise["id"], games_dir, player_id, entry, ok=False)
        faster = uci in exercise.get("slower_mates", [])
        raise ExerciseError(409, FASTER_MATE if faster else NOT_THE_MOVE)
    side = _player_side(state, player_id)
    # The attempt before the move : a mate ends the game inside play_move, and a
    # reader woken by the finished game must find it (#254). A SAN the board
    # refuses is refused by play_move as before, nothing counted.
    if validate_san_strict(state.board, move_san).ok:
        _attempt(exercise["id"], games_dir, player_id, entry, ok=True)
    result = state.play_move(move_san, by=player_id)
    _finish(state, side, SOLVED_NOTE)
    return {**result, "result": state.metadata.result}


def answer(games_dir: Path, player_id: str, exercise_id: str, squares: list[str]) -> dict:
    """Answer « what is attacked ? » in the exercise's open game ; the exercise.

    The right set of squares wins the game ; any other is refused (409)
    and the player may answer again.
    """
    exercise = next(
        (e for e in read_exercises(games_dir, player_id) if e.get("id") == exercise_id), None
    )
    if exercise is None:
        raise ExerciseError(404, "Exercice inconnu")
    if exercise["kind"] != "attacked":
        raise ExerciseError(409, "Cet exercice se résout par un coup")
    if not exercise.get("game_ids"):
        raise ExerciseError(409, "Lancez d'abord l'exercice")
    game_id = exercise["game_ids"][-1]
    given = sorted({str(s).strip().lower() for s in squares})
    if any(s not in chess.SQUARE_NAMES for s in given):
        raise ExerciseError(422, "Une case s'écrit de a1 à h8")
    with game_lock(game_id, games_dir):
        state = GameState.load(game_id, games_dir=games_dir)
        if state.metadata.result != "*":
            raise ExerciseError(409, "Cet exercice est terminé")
        _refuse_if_in_play(games_dir, exercise, "answer")
        entry = {"game_id": game_id, "squares": given}
        if given != exercise["solution_squares"]:
            _attempt(exercise_id, games_dir, player_id, entry, ok=False)
            raise ExerciseError(409, "Ce ne sont pas les bonnes cases")
        # The attempt before the end : a reader woken by the finished game finds it (#254).
        exercise = _attempt(exercise_id, games_dir, player_id, entry, ok=True)
        _finish(state, _player_side(state, player_id), SOLVED_NOTE)
    return public_view(exercise)


def _ids(*names: str | None) -> set[str]:
    """Normalised ids of ``names`` ; a name no account carries gives none."""
    found = set()
    for name in names:
        try:
            found.add(registry.player_id_of(name))
        except registry.RegistryError:
            continue
    return found


def report_for_player(games_dir: Path, player_id: str, game_id: str) -> dict:
    """The report of ``game_id`` if ``player_id`` plays in it or arbitrates it."""
    state = GameState.load(game_id, games_dir=games_dir)
    meta = state.metadata
    if player_id not in _ids(meta.white, meta.black, meta.arbiter):
        raise ExerciseError(403, REPORT_FORBIDDEN)
    found = read_report(games_dir, game_id)
    if found is None:
        raise ExerciseError(404, REPORT_NOT_FOUND)
    return found
