"""The repertoire to read : the discovery mode (#407).

* ``GET /api/me/repertoire/{color}/tree`` : the stored repertoire as a tree
  (:mod:`palamede_chessboard.repertoire_tree`), for the viewer's reading
  mode (PR 1).
* ``GET /api/me/repertoire/{color}/chapters`` and ``…/explain?fen=`` : the
  coach's reads (:mod:`palamede_chessboard.repertoire_coach`, PR 3), twins
  of the MCP tools ``chess_list_repertoire_chapters`` and
  ``chess_explain_repertoire_position``.

Apart from :mod:`.repertoire` : the routes there already fill its budget.
Always the token's player's (#373, #34), never a name taken from the request.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request, Response

from palamede_chessboard import repertoire, repertoire_coach, repertoire_tree
from palamede_chessboard.viewer.models import _games_dir
from palamede_chessboard.viewer.routers.players import player_of_token
from palamede_chessboard.viewer.routers.repertoire import Color, _etag, _refused

#: A FEN is under 100 characters ; the bound keeps a made-up one short.
FEN_MAX = 120


def build_repertoire_read_router() -> APIRouter:
    """Return the repertoire-reading ``APIRouter`` ready to mount on ``build_app``."""
    router = APIRouter(tags=["repertoire"])

    @router.get("/api/me/repertoire/{color}/tree")
    def my_repertoire_tree(color: Color, request: Request, response: Response) -> dict:
        who = player_of_token(request)["player"]
        try:
            text = repertoire.read(_games_dir(), who, color)
        except repertoire.RepertoireError as exc:
            raise _refused(exc) from exc
        version = repertoire.version_of(text)
        response.headers["ETag"] = _etag(version)
        response.headers["Cache-Control"] = "no-store"
        return {"color": color, "version": version, "tree": repertoire_tree.tree(text, color)}

    @router.get("/api/me/repertoire/{color}/chapters")
    def my_repertoire_chapters(color: Color, request: Request) -> dict:
        who = player_of_token(request)["player"]
        try:
            return repertoire_coach.chapters(_games_dir(), who, color)
        except repertoire.RepertoireError as exc:
            raise _refused(exc) from exc

    @router.get("/api/me/repertoire/{color}/explain")
    def my_repertoire_explain(
        color: Color, request: Request, fen: str = Query(min_length=1, max_length=FEN_MAX)
    ) -> dict:
        who = player_of_token(request)["player"]
        try:
            return repertoire_coach.explain(_games_dir(), who, color, fen)
        except repertoire.RepertoireError as exc:  # before ValueError : it is one
            raise _refused(exc) from exc
        except ValueError as exc:
            raise HTTPException(422, "FEN illisible : une position complète est attendue") from exc

    return router
