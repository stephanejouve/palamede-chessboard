"""Routes for the player's opening repertoire (#373, step 1).

* ``GET /api/me/repertoire`` — per colour, what is stored (lines,
  positions, version, date) or ``null``.
* ``GET /api/me/repertoire/{color}`` — the PGN itself, its version in the
  ``ETag`` header : the export, and the read before a write.
* ``PUT /api/me/repertoire/{color}`` — body ``{pgn}`` : creates the colour,
  or replaces it when ``If-Match`` names the version read (428 without it,
  412 when it changed meanwhile). An invalid PGN is a 422, nothing written.
  Several chapters (a study export) are merged into one tree (step 3a) ;
  ``imported`` in the answer says how many, empty or already there.
* ``POST /api/me/repertoire/{color}/merge`` — body ``{pgn}`` : adds its
  chapters to the stored tree instead of replacing it (step 3d) ; creating
  needs no version, adding to it names the version read (``If-Match``).
* ``DELETE /api/me/repertoire/{color}`` — with ``If-Match`` too ; the review
  of the colour goes with it.
* ``GET /api/me/repertoire/{color}/review`` — the review queue (step 3b) :
  positions new, due, waiting, mastered.
* ``POST /api/me/repertoire/{color}/review/step`` — body ``{moves, move, chapter?}`` :
  the server replays ``moves``, judges ``move`` and plays the opponent's
  reply (:mod:`palamede_chessboard.repertoire_review`). A move unreadable,
  illegal or off the repertoire's path is a 422 and counts for nothing.

The owner is the token's player (account classes : ``api``, ``browser``,
``device``), never a name from the request ; a player reaches only their
own repertoire, so there is no other player's id to guess. Same storage
as the future MCP tools, which wait for the strict mode (#268).
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Literal

from fastapi import APIRouter, Header, HTTPException, Request, Response
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, ConfigDict, Field

from palamede_chessboard import repertoire, repertoire_review
from palamede_chessboard.viewer.models import _games_dir
from palamede_chessboard.viewer.routers.players import player_of_token

log = logging.getLogger(__name__)

Color = Literal["white", "black"]
PGN_MEDIA = "application/x-chess-pgn"


class RepertoirePayload(BaseModel):
    """Body of ``PUT /api/me/repertoire/{color}`` ; any other field is refused (422)."""

    model_config = ConfigDict(extra="forbid")

    pgn: str = Field(max_length=repertoire.MAX_BYTES)
    #: Plies kept from the start of the game (step 3e) ; the default keeps an opening.
    max_ply: int = Field(default=repertoire.MAX_PLY, ge=1, le=repertoire.MAX_PLY_LIMIT)


class ReviewStep(BaseModel):
    """Body of ``POST /api/me/repertoire/{color}/review/step`` ; extra fields refused."""

    model_config = ConfigDict(extra="forbid")

    moves: list[str] = Field(default_factory=list, max_length=repertoire_review.MAX_PLIES)
    move: str | None = Field(default=None, max_length=16)
    #: Keep to one study chapter (#147, step 2b) ; ``None`` : the whole repertoire.
    chapter: str | None = Field(default=None, min_length=1, max_length=200)


def _etag(version: str) -> str:
    return f'"{version}"'


def _version(if_match: str | None) -> str | None:
    """The version named by ``If-Match``, quotes and weak prefix removed."""
    if if_match is None:
        return None
    return if_match.strip().removeprefix("W/").strip('"')


def _refused(exc: repertoire.RepertoireError) -> HTTPException:
    if isinstance(exc, repertoire.NotFound):
        return HTTPException(404, str(exc))
    if isinstance(exc, repertoire.VersionRequired):
        return HTTPException(428, str(exc))
    if isinstance(exc, repertoire.StaleVersion):
        return HTTPException(412, str(exc))
    return HTTPException(422, str(exc))


def _stored_by(
    store: Callable[..., repertoire.Summary],
    color: str,
    payload: RepertoirePayload,
    request: Request,
    response: Response,
    if_match: str | None,
) -> dict:
    """Write the payload with ``store`` (replace or add, step 3d) ; the new summary."""
    who = player_of_token(request)["player"]
    try:
        summary = store(
            _games_dir(),
            who,
            color,
            payload.pgn,
            if_match=_version(if_match),
            max_ply=payload.max_ply,
        )
    except repertoire.RepertoireError as exc:
        raise _refused(exc) from exc
    log.info("repertoire : %s wrote %s (%d lines)", who, color, summary.lines)
    response.headers["ETag"] = _etag(summary.version)
    return {"player": who, **summary.to_dict()}


def build_repertoire_router() -> APIRouter:
    """Return the ``repertoire`` ``APIRouter`` ready to mount on ``build_app``."""
    router = APIRouter(tags=["repertoire"])

    @router.get("/api/me/repertoire")
    def my_repertoire(request: Request, response: Response) -> dict:
        who = player_of_token(request)["player"]
        response.headers["Cache-Control"] = "no-store"
        return {"player": who, "colors": repertoire.overview(_games_dir(), who)}

    @router.get("/api/me/repertoire/{color}")
    def my_repertoire_pgn(color: Color, request: Request) -> PlainTextResponse:
        who = player_of_token(request)["player"]
        try:
            text = repertoire.read(_games_dir(), who, color)
        except repertoire.RepertoireError as exc:
            raise _refused(exc) from exc
        headers = {
            "ETag": _etag(repertoire.version_of(text)),
            "Cache-Control": "no-store",
            "Content-Disposition": f'attachment; filename="repertoire-{who}-{color}.pgn"',
        }
        return PlainTextResponse(text, media_type=PGN_MEDIA, headers=headers)

    @router.put("/api/me/repertoire/{color}")
    def put_my_repertoire(
        color: Color,
        payload: RepertoirePayload,
        request: Request,
        response: Response,
        if_match: str | None = Header(default=None),
    ) -> dict:
        return _stored_by(repertoire.write, color, payload, request, response, if_match)

    @router.post("/api/me/repertoire/{color}/merge")
    def merge_my_repertoire(
        color: Color,
        payload: RepertoirePayload,
        request: Request,
        response: Response,
        if_match: str | None = Header(default=None),
    ) -> dict:
        return _stored_by(repertoire.merge, color, payload, request, response, if_match)

    @router.delete("/api/me/repertoire/{color}")
    def delete_my_repertoire(
        color: Color, request: Request, if_match: str | None = Header(default=None)
    ) -> dict:
        who = player_of_token(request)["player"]
        try:
            repertoire.delete(_games_dir(), who, color, if_match=_version(if_match))
        except repertoire.RepertoireError as exc:
            raise _refused(exc) from exc
        log.info("repertoire : %s deleted %s", who, color)
        return {"player": who, "color": color, "deleted": True}

    _add_review_routes(router)
    return router


def _add_review_routes(router: APIRouter) -> None:
    """The review of a colour (#373, step 3b) : its queue, and one step of a line."""

    @router.get("/api/me/repertoire/{color}/review")
    def my_review(color: Color, request: Request, response: Response) -> dict:
        who = player_of_token(request)["player"]
        try:
            queue = repertoire_review.overview(_games_dir(), who, color)
        except repertoire.RepertoireError as exc:
            raise _refused(exc) from exc
        response.headers["Cache-Control"] = "no-store"
        return {"player": who, **queue}

    @router.post("/api/me/repertoire/{color}/review/step")
    def my_review_step(color: Color, payload: ReviewStep, request: Request) -> dict:
        who = player_of_token(request)["player"]
        try:
            return repertoire_review.step(
                _games_dir(), who, color, payload.moves, payload.move, chapter=payload.chapter
            )
        except repertoire.RepertoireError as exc:
            raise _refused(exc) from exc
