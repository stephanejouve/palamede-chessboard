"""The opening's name along a line : the page's permanent trail (#147, step 2).

``POST /api/openings`` : the positions of the line shown (a live game, an
imported one, a lesson), in their order ; the answer names the line up to
each of them (:func:`palamede_chessboard.openings.along`). Public, like the
table it reads (Lichess's, CC0) : nothing is stored, nothing is read from a
game, the page sends what it already shows.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from palamede_chessboard import openings
from palamede_chessboard.repertoire_coach import FEN_MAX
from palamede_chessboard.repertoire_review import MAX_PLIES


class OpeningsPayload(BaseModel):
    """Body of ``POST /api/openings`` ; any other field is refused (422)."""

    model_config = ConfigDict(extra="forbid")

    fens: list[str] = Field(min_length=1, max_length=MAX_PLIES + 1)


def build_openings_router() -> APIRouter:
    """Return the openings ``APIRouter`` ready to mount on ``build_app``."""
    router = APIRouter(tags=["openings"])

    @router.post("/api/openings")
    def openings_along(payload: OpeningsPayload) -> dict:
        if any(len(fen) > FEN_MAX for fen in payload.fens):
            raise HTTPException(status_code=422, detail=f"FEN trop longue ({FEN_MAX} au plus)")
        try:
            return {"openings": openings.along(payload.fens)}
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=f"FEN illisible : {exc}") from exc

    return router
