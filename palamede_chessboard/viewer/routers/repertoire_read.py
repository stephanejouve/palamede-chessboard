"""The repertoire to read : the discovery mode (#407, PR 1).

``GET /api/me/repertoire/{color}/tree`` : the stored repertoire of the
token's player as a tree (:mod:`palamede_chessboard.repertoire_tree`),
for the viewer's reading mode. Apart from :mod:`.repertoire` : the routes
there already fill its budget. Always the token's player's (#373, #34),
never a name taken from the request.
"""

from __future__ import annotations

from fastapi import APIRouter, Request, Response

from palamede_chessboard import repertoire, repertoire_tree
from palamede_chessboard.viewer.models import _games_dir
from palamede_chessboard.viewer.routers.players import player_of_token
from palamede_chessboard.viewer.routers.repertoire import Color, _etag, _refused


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

    return router
