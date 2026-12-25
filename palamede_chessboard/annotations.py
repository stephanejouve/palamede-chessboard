"""Shapes a coach draws on the board, outside the PGN (#395, PR 2).

During a coaching session an agent shows an arrow or a square on the
position it talks about : ``chess_set_board_annotations`` (MCP) or
``POST /api/annotations``. The shapes are chessground's, like the ones a
PGN's comments carry (:mod:`palamede_chessboard.shapes`) :
``{"orig", "dest"?, "brush"}``.

* **Per ply** : a set of shapes belongs to one position of the game ;
  setting it again replaces it, an empty set removes it.
* **Outside the PGN** : a side-car ``<games_dir>/annotations/<game_id>.json``
  (``{"<ply>": [shapes]}``), written atomically under a lock ; the game
  itself is never touched.
* **Bounded** : a ply within the game, squares of the board, the four
  brushes, at most :data:`MAX_SHAPES` per ply. Anything else is refused
  (:class:`AnnotationRefusedError`), nothing written.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from palamede_chessboard import _atomic
from palamede_chessboard.chessboard_state import GameState
from palamede_chessboard.errors import AnnotationRefusedError
from palamede_chessboard.paths import GAMES_DIR, _annotations_path, _validate_game_id
from palamede_chessboard.shapes import BRUSHES

MAX_SHAPES = 64
FILE_MODE = 0o644
_SQUARE = re.compile(r"^[a-h][1-8]$")


def _checked(shapes: object) -> list[dict[str, str]]:
    """``shapes`` as chessground's, or :class:`AnnotationRefusedError`."""
    if not isinstance(shapes, list) or len(shapes) > MAX_SHAPES:
        raise AnnotationRefusedError(f"shapes must be a list of at most {MAX_SHAPES}")
    out: list[dict[str, str]] = []
    for shape in shapes:
        if not isinstance(shape, dict) or set(shape) - {"orig", "dest", "brush"}:
            raise AnnotationRefusedError("a shape is {orig, dest?, brush}")
        orig, dest, brush = shape.get("orig"), shape.get("dest"), shape.get("brush")
        if not isinstance(orig, str) or not _SQUARE.match(orig):
            raise AnnotationRefusedError(f"orig must be a square (a1 … h8) : {orig!r}")
        if dest is not None and (not isinstance(dest, str) or not _SQUARE.match(dest)):
            raise AnnotationRefusedError(f"dest must be a square (a1 … h8) : {dest!r}")
        if brush not in BRUSHES:
            raise AnnotationRefusedError(f"brush must be one of {', '.join(BRUSHES)} : {brush!r}")
        out.append(
            {"orig": orig, **({"dest": dest} if dest and dest != orig else {}), "brush": brush}
        )
    return out


def _plies(game_id: str, games_dir: Path) -> int:
    """The game's number of plies ; :class:`GameNotFoundError` if there is no such game."""
    return len(GameState.load(game_id, games_dir=games_dir).san_history)


def get_annotations(game_id: str, *, games_dir: Path | None = None) -> dict[int, list[dict]]:
    """The game's shapes, by ply ; ``{}`` when none were drawn."""
    _validate_game_id(game_id)
    path = _annotations_path(games_dir or GAMES_DIR, game_id)
    try:
        stored = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    return {int(ply): shapes for ply, shapes in stored.items()}


def _write(path: Path, annotations: dict[int, list[dict]]) -> None:
    if not annotations and not path.exists():
        return
    by_ply = {str(ply): annotations[ply] for ply in sorted(annotations)}
    _atomic.write_json(path, by_ply, mode=FILE_MODE)


def set_annotations(
    game_id: str, *, ply: int, shapes: object, games_dir: Path | None = None
) -> dict[int, list[dict]]:
    """Draw ``shapes`` on position ``ply`` (replacing those there) ; all of the game's."""
    _validate_game_id(game_id)
    games_dir = games_dir or GAMES_DIR
    checked = _checked(shapes)
    plies = _plies(game_id, games_dir)
    if not isinstance(ply, int) or isinstance(ply, bool) or not 0 <= ply <= plies:
        raise AnnotationRefusedError(f"ply must be between 0 and {plies}")
    path = _annotations_path(games_dir, game_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    with _atomic.locked(path):
        annotations = get_annotations(game_id, games_dir=games_dir)
        if checked:
            annotations[ply] = checked
        else:
            annotations.pop(ply, None)
        _write(path, annotations)
    return annotations


def clear_annotations(
    game_id: str, *, ply: int | None = None, games_dir: Path | None = None
) -> dict[int, list[dict]]:
    """Erase the shapes of ``ply``, or all of them ; what is left."""
    _validate_game_id(game_id)
    games_dir = games_dir or GAMES_DIR
    _plies(game_id, games_dir)  # an unknown game is refused, not silently « cleared »
    path = _annotations_path(games_dir, game_id)
    if not path.parent.is_dir():
        return {}
    with _atomic.locked(path):
        annotations = get_annotations(game_id, games_dir=games_dir)
        if ply is None:
            annotations = {}
        else:
            annotations.pop(ply, None)
        _write(path, annotations)
    return annotations
