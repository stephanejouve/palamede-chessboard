"""Handlers of the coach's repertoire tools (#407, PR 3).

Closed by default, tool by tool : the repertoire is the token's player's
(#373, #34), so without a valid token the call is refused, whatever the
server's global mode (#268). There is no player argument to name someone
else.
"""

from __future__ import annotations

from pathlib import Path

from palamede_chessboard import repertoire, repertoire_coach
from palamede_chessboard._mcp_tool_handlers._players import _token_player
from palamede_chessboard.players import registry

UNAUTHENTICATED = {
    "status": "error",
    "code": "UNAUTHENTICATED",
    "reason": "Jeton de joueur requis : le répertoire est celui du joueur du jeton",
}


def _caller(games_dir: Path) -> tuple[str | None, dict | None]:
    """The token's player, or the error to answer instead."""
    try:
        who, _ = _token_player(games_dir)
    except registry.RegistryError:
        return None, {"status": "error", "code": "REGISTRY_UNREADABLE"}
    return (who, None) if who else (None, UNAUTHENTICATED)


def _color(arguments: dict) -> str | None:
    color = arguments.get("color")
    return color if color in repertoire.COLORS else None


async def _handle_chess_list_repertoire_chapters(arguments: dict, games_dir: Path) -> dict:
    who, refused = _caller(games_dir)
    if refused:
        return refused
    color = _color(arguments)
    if color is None or who is None:
        return {"status": "error", "code": "INVALID_COLOR", "reason": "color : white ou black"}
    try:
        return {"status": "ok", **repertoire_coach.chapters(games_dir, who, color)}
    except repertoire.RepertoireError as exc:
        return {"status": "error", "code": "NOT_FOUND", "reason": str(exc)}


async def _handle_chess_explain_repertoire_position(arguments: dict, games_dir: Path) -> dict:
    who, refused = _caller(games_dir)
    if refused:
        return refused
    color = _color(arguments)
    if color is None or who is None:
        return {"status": "error", "code": "INVALID_COLOR", "reason": "color : white ou black"}
    fen = arguments.get("fen")
    if not isinstance(fen, str) or not 0 < len(fen) <= repertoire_coach.FEN_MAX:
        return {"status": "error", "code": "INVALID_FEN", "reason": "FEN illisible"}
    try:
        return {"status": "ok", **repertoire_coach.explain(games_dir, who, color, fen)}
    except repertoire.RepertoireError as exc:  # before ValueError : it is one
        return {"status": "error", "code": "NOT_FOUND", "reason": str(exc)}
    except ValueError:
        return {"status": "error", "code": "INVALID_FEN", "reason": "FEN illisible"}
