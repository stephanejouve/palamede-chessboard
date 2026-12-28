"""Routes for the unified hardware status pill (#147 step 5, #298, #396).

* ``POST /api/hardware/status`` — reports the caller's physical board state
  (``chessnut``, ``chessconnect`` or ``mouse``) and sync status, stored in
  memory with a 15 s TTL.
* ``GET /api/hardware/status`` — returns the caller's current hardware status,
  or the default ``mouse`` / ``disconnected`` state once expired.

Always scoped to the authenticated token's player (#34, #351). Zero PII.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from palamede_chessboard.viewer.hardware import MAX_FEN_LEN, STORE, Source, Sync
from palamede_chessboard.viewer.routers.players import player_of_token


class HardwareStatusPayload(BaseModel):
    """Body of ``POST /api/hardware/status`` ; extra fields are refused (422)."""

    model_config = ConfigDict(extra="forbid")

    source: Source
    sync: Sync
    fen: str | None = Field(default=None, max_length=MAX_FEN_LEN)


def build_hardware_router() -> APIRouter:
    """Return the ``hardware`` ``APIRouter`` ready to mount on ``build_app``."""
    router = APIRouter(tags=["Tablier"])

    @router.post("/api/hardware/status")
    def post_hardware_status(
        payload: HardwareStatusPayload, request: Request, response: Response
    ) -> dict:
        who = player_of_token(request)["player"]
        response.headers["Cache-Control"] = "no-store"
        try:
            return STORE.update(who, source=payload.source, sync=payload.sync, fen=payload.fen)
        except ValueError as exc:
            raise HTTPException(422, "FEN invalide : position illisible") from exc

    @router.get("/api/hardware/status")
    def get_hardware_status(request: Request, response: Response) -> dict:
        who = player_of_token(request)["player"]
        response.headers["Cache-Control"] = "no-store"
        return STORE.get(who)

    return router
