"""Routes for the games imported from elsewhere (#376, step 1 : HTTP).

* ``POST /api/me/imports`` — body ``{pgn}`` or ``{url}`` (a ``lichess.org``
  link), exactly one : 201 and the summary, with the names of the headers
  removed because they may hold a credential (``stripped_headers``) ; 409
  when already imported, 413 over the size cap, 422 for anything refused,
  502 when Lichess does not answer.
* ``GET /api/me/imports`` — the player's imports, the most recent first.
* ``GET /api/me/imports/{game_id}`` — the stored PGN.
* ``GET /api/me/imports/{game_id}/positions`` — the positions to replay it
  in the viewer, the shape of ``/api/positions`` (#376, step 2).
* ``POST /api/me/imports/{game_id}/drill`` — one step of a training on a
  passage of the game (#376, step 3) : the server plays the other side's
  moves, judges the player's (:mod:`palamede_chessboard.drill`).
* ``DELETE /api/me/imports/{game_id}``.

The owner is the token's player, never a name from the request. An
imported game is private : another player's id answers 404, as an id that
does not exist, and it never shows in ``/api/games``. The MCP tool comes
next (#376, step 3, after the strict mode #268).
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, ConfigDict

from palamede_chessboard import drill, imports
from palamede_chessboard.chessboard_state import GameState
from palamede_chessboard.viewer.models import _games_dir
from palamede_chessboard.viewer.routers.players import player_of_token
from palamede_chessboard.viewer.routers.positions import walk_positions

log = logging.getLogger(__name__)

PGN_MEDIA = "application/x-chess-pgn"


class ImportPayload(BaseModel):
    """Body of ``POST /api/me/imports`` : ``pgn`` or ``url`` ; any other field is refused."""

    model_config = ConfigDict(extra="forbid")

    pgn: str | None = None
    url: str | None = None


class DrillPayload(BaseModel):
    """Body of ``POST /api/me/imports/{game_id}/drill`` : the passage and the step."""

    model_config = ConfigDict(extra="forbid")

    side: str
    start: int
    end: int
    ply: int
    uci: str | None = None


def _refused(exc: imports.ImportRefused) -> HTTPException:
    if isinstance(exc, imports.NotFound):
        return HTTPException(404, str(exc))
    if isinstance(exc, imports.AlreadyImported):
        return HTTPException(409, str(exc))
    if isinstance(exc, imports.TooLarge):
        return HTTPException(413, str(exc))
    if isinstance(exc, imports.LichessUnavailable):
        return HTTPException(502, str(exc))
    return HTTPException(422, str(exc))


def _my_import(request: Request, game_id: str) -> GameState:
    """The token's player's import, as a game ; 404 as an unknown game otherwise."""
    who = player_of_token(request)["player"]
    try:
        return imports.load(_games_dir(), who, game_id)
    except imports.ImportRefused as exc:
        raise _refused(exc) from exc


def build_imports_router() -> APIRouter:
    """Return the ``imports`` ``APIRouter`` ready to mount on ``build_app``."""
    router = APIRouter(tags=["imports"])

    @router.post("/api/me/imports", status_code=201)
    def import_game(payload: ImportPayload, request: Request, response: Response) -> dict:
        who = player_of_token(request)["player"]
        if (payload.pgn is None) == (payload.url is None):
            raise HTTPException(422, "Donnez soit un PGN (pgn), soit un lien Lichess (url)")
        try:
            if payload.url is not None:
                summary, stripped = imports.store_lichess(_games_dir(), who, payload.url)
            else:
                assert payload.pgn is not None  # narrows for mypy
                summary, stripped = imports.store(_games_dir(), who, payload.pgn)
        except imports.ImportRefused as exc:
            raise _refused(exc) from exc
        response.headers["Cache-Control"] = "no-store"
        return {"player": who, **summary.to_dict(), "stripped_headers": stripped}

    @router.get("/api/me/imports")
    def my_imports(request: Request, response: Response) -> dict:
        who = player_of_token(request)["player"]
        response.headers["Cache-Control"] = "no-store"
        return {"player": who, "games": imports.listing(_games_dir(), who)}

    @router.get("/api/me/imports/{game_id}")
    def my_import_pgn(game_id: str, request: Request) -> PlainTextResponse:
        who = player_of_token(request)["player"]
        try:
            text = imports.read(_games_dir(), who, game_id)
        except imports.ImportRefused as exc:
            raise _refused(exc) from exc
        headers = {
            "Cache-Control": "no-store",
            "Content-Disposition": f'attachment; filename="{game_id}.pgn"',
        }
        return PlainTextResponse(text, media_type=PGN_MEDIA, headers=headers)

    @router.get("/api/me/imports/{game_id}/positions")
    def my_import_positions(game_id: str, request: Request, response: Response) -> dict:
        state = _my_import(request, game_id)
        response.headers["Cache-Control"] = "no-store"
        return {
            "headers": state.metadata.to_pgn_headers(),
            "positions": walk_positions(state),
            "result": state.metadata.result,
        }

    @router.post("/api/me/imports/{game_id}/drill")
    def drill_step(
        game_id: str, payload: DrillPayload, request: Request, response: Response
    ) -> dict:
        state = _my_import(request, game_id)
        try:
            result = drill.step(state, **payload.model_dump())
        except drill.DrillRefused as exc:
            raise HTTPException(422, str(exc)) from exc
        response.headers["Cache-Control"] = "no-store"
        return result

    @router.delete("/api/me/imports/{game_id}")
    def delete_my_import(game_id: str, request: Request) -> dict:
        who = player_of_token(request)["player"]
        try:
            imports.delete(_games_dir(), who, game_id)
        except imports.ImportRefused as exc:
            raise _refused(exc) from exc
        log.info("imports : %s deleted %s", who, game_id)
        return {"player": who, "game_id": game_id, "deleted": True}

    return router
