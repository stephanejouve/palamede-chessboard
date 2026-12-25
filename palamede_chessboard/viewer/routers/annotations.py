"""Routes of the shapes a coach draws on the board (#395, PR 2).

* ``GET /api/annotations?game_id=…`` — the game's shapes by ply, read by
  the viewer like the commentary (no token : same as ``/api/commentary``).
* ``POST /api/annotations?game_id=…`` — body ``{ply, shapes}`` : draws on a
  ply, replacing what was there ; the MCP's ``chess_set_board_annotations``.
* ``DELETE /api/annotations?game_id=…[&ply=…]`` — erases a ply, or all ;
  the MCP's ``chess_clear_board_annotations``.

Writing is a commenter's right, as for a comment : a player of the game,
its arbiter or a declared spectator (``players/observe.py``).
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from palamede_chessboard.board_annotations import (
    MAX_SHAPES,
    clear_annotations,
    get_annotations,
    set_annotations,
)
from palamede_chessboard.chessboard_state import GameState
from palamede_chessboard.errors import AnnotationRefusedError, ChessboardError, GameNotFoundError
from palamede_chessboard.players.observe import authorize_move
from palamede_chessboard.viewer.models import _games_dir

_REFUSALS = {
    "UNAUTHENTICATED": (401, "Jeton de joueur requis ou invalide (bouton 🔑)"),
    "NOT_ALLOWED": (403, "Vous n'êtes ni joueur, ni arbitre, ni spectateur de cette partie"),
    "REGISTRY_UNREADABLE": (503, "Registre des joueurs illisible : annotation refusée"),
}


class AnnotationsPayload(BaseModel):
    """Body of ``POST /api/annotations`` ; any other field is refused (422)."""

    model_config = ConfigDict(extra="forbid")

    ply: int = Field(ge=0)
    shapes: list[dict] = Field(max_length=MAX_SHAPES)


def _by_ply(game_id: str, annotations: dict[int, list[dict]]) -> dict:
    return {"game_id": game_id, "annotations": {str(p): s for p, s in sorted(annotations.items())}}


def _as_commenter(game_id: str, request: Request, tool: str) -> None:
    """:class:`HTTPException` unless the token may annotate ``game_id`` (404 if no game)."""
    try:
        state = GameState.load(game_id, games_dir=_games_dir())
    except GameNotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ChessboardError as exc:  # malformed id : 400, not 500
        raise HTTPException(400, str(exc)) from exc
    _, code = authorize_move(request.headers, state, _games_dir(), tool)
    if code is None:
        return
    status, message = _REFUSALS.get(code, (403, "Annotation refusée"))
    headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
    raise HTTPException(status, f"{message} ({code})", headers=headers)


def build_annotations_router() -> APIRouter:
    """Return the ``annotations`` ``APIRouter`` ready to mount on ``build_app``."""
    router = APIRouter(tags=["annotations"])

    @router.get("/api/annotations")
    def annotations_get(game_id: str) -> dict:
        try:
            return _by_ply(game_id, get_annotations(game_id, games_dir=_games_dir()))
        except ChessboardError as exc:
            raise HTTPException(400, str(exc)) from exc

    @router.post("/api/annotations")
    def annotations_post(game_id: str, payload: AnnotationsPayload, request: Request) -> dict:
        _as_commenter(game_id, request, "chess_set_board_annotations")
        try:
            drawn = set_annotations(
                game_id, ply=payload.ply, shapes=payload.shapes, games_dir=_games_dir()
            )
        except AnnotationRefusedError as exc:
            raise HTTPException(422, str(exc)) from exc
        return _by_ply(game_id, drawn)

    @router.delete("/api/annotations")
    def annotations_delete(game_id: str, request: Request, ply: int | None = None) -> dict:
        _as_commenter(game_id, request, "chess_clear_board_annotations")
        return _by_ply(game_id, clear_annotations(game_id, ply=ply, games_dir=_games_dir()))

    return router
