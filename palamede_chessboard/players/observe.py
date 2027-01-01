"""Observation mode of player authentication (#34, step 2).

With ``PALAMEDE_AUTH_MODE=observe``, every MCP tool call is checked
against the authorisation rules of #34 §2 and the verdict is appended
to ``<registry dir>/auth_observations.jsonl`` (``0600``). **Nothing is
refused** and the answer to the client is unchanged : the journal shows
what strict mode (step 3) would refuse, before anyone is locked out.

Identity comes **only** from the ``Authorization: Bearer plm_…`` token
(rule of #34 : never from ``by``, never from the source address — the
DSM proxy, Home Assistant and Vacuula all share ``127.0.0.1``). ``by``
is kept for the audit and compared to the token's identity.

The token itself is never written anywhere. An error while observing
is logged and swallowed : observation must never break a game.

The journal stays small (#65) : an allowed read (a tool without a rule
of #34 §2, called with a valid token) is not written, since agents call
them in a loop during a game and strict mode is decided on the
refusals and the ``by`` mismatches ; and past :data:`MAX_JOURNAL_BYTES`
the journal is moved to ``auth_observations.jsonl.1``, the previous one
dropped.
"""

from __future__ import annotations

import json
import logging
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from palamede_chessboard import _atomic, refusals
from palamede_chessboard.chess_elo import normalize_identity
from palamede_chessboard.players import registry

log = logging.getLogger(__name__)

AUTH_MODE_ENV = "PALAMEDE_AUTH_MODE"
OBSERVATIONS_FILENAME = "auth_observations.jsonl"
#: Size past which the journal is rotated : one previous file kept (#65).
MAX_JOURNAL_BYTES = 10 * 1024 * 1024

#: Tools callable without a token even in strict mode (#268, decision m5r2).
PUBLIC_TOOLS: frozenset[str] = frozenset({"chess_whoami"})

#: MCP-only refusal texts; shared codes come from :func:`refusals.refusal_text`.
_STRICT_REFUSALS: dict[str, str] = {
    "NOT_ALLOWED": "Vous n'êtes ni joueur, ni arbitre, ni spectateur de cette partie",
    "NOT_YOUR_ACCOUNT": "Vous ne pouvez modifier que les préférences de votre propre compte",
    "BY_MISMATCH": "L'identité déclarée (by) ne correspond pas au jeton",
}

#: Tool → who may call it, per #34 §2. Tools not listed are reads :
#: any authenticated caller.
_TURN = "player_to_move"
_PLAYERS = "players"
_CREATOR = "creator"
_COMMENTER = "commenter"
_CLOCK = "players_or_arbiter"
_OWN_ACCOUNT = "own_account"
RULES: dict[str, str] = {
    "chess_play_move": _TURN,
    "chess_resign": _PLAYERS,
    "chess_offer_draw": _PLAYERS,
    "chess_agree_draw": _PLAYERS,
    "chess_decline_draw": _PLAYERS,
    "chess_create_game": _CREATOR,
    "chess_create_lesson": _CREATOR,
    "chess_post_commentary": _COMMENTER,
    "chess_set_board_annotations": _COMMENTER,  # a coach's shapes (#395) : like a comment
    "chess_clear_board_annotations": _COMMENTER,
    "chess_clock_start": _CLOCK,
    "chess_set_player_preferences": _OWN_ACCOUNT,
}


def auth_mode() -> str:
    """``off`` (default, and for any unknown value), ``observe`` or ``strict``."""
    mode = os.environ.get(AUTH_MODE_ENV, "off").strip().lower()
    if mode not in ("off", "observe", "strict"):
        log.warning("%s=%r is not supported : treated as off", AUTH_MODE_ENV, mode)
        return "off"
    return mode


def bearer_token(headers: Any) -> str | None:
    """The token of an ``Authorization: Bearer …`` header, else ``None``."""
    value = headers.get("authorization") if headers is not None else None
    if not value:
        return None
    scheme, _, token = str(value).partition(" ")
    return token.strip() or None if scheme.lower() == "bearer" else None


def _norm(name: object) -> str:
    return normalize_identity(name) if isinstance(name, str) else ""


def _game_roles(game_id: object, games_dir: Path) -> dict | None:
    """Players, arbiter, spectators and player to move ; ``None`` if no game."""
    from palamede_chessboard.chessboard_state import GameState
    from palamede_chessboard.errors import ChessboardError

    if not isinstance(game_id, str):
        return None
    try:
        state = GameState.load(game_id, games_dir=games_dir)
    except (ChessboardError, OSError, ValueError):
        return None
    return roles_of(state)


def roles_of(state: Any) -> dict:
    """Roles of an **already loaded** game : no second read, so a caller
    that checks then plays acts on the very position it checked.

    ``white`` / ``black`` are the PGN names. ``seats`` gives, per colour,
    who holds it (#280) : that name, plus the members of its relay team
    (``WhiteTeam`` / ``BlackTeam``, set at creation). ``players`` and
    ``to_move`` are sets of identities built from the seats.
    """
    meta = state.metadata
    white, black = _norm(meta.white), _norm(meta.black)
    seats = {
        "white": frozenset({white} | {_norm(m) for m in meta.white_team}),
        "black": frozenset({black} | {_norm(m) for m in meta.black_team}),
    }
    return {
        "white": white,
        "black": black,
        "seats": seats,
        "players": seats["white"] | seats["black"],
        "arbiter": _norm(meta.arbiter),
        "spectators": {_norm(s) for s in meta.spectators},
        "to_move": seats["white"] if state.board.turn else seats["black"],
    }


def _by_players(by: object, roles: dict | None) -> frozenset[str]:
    """Identities ``by`` names : ``white`` / ``black`` resolve to that seat."""
    if not isinstance(by, str) or not by.strip():
        return frozenset()
    side = by.strip().lower()
    if roles is not None and side in ("white", "black"):
        return frozenset(roles["seats"][side])
    return frozenset({_norm(by)})


def _creator_allowed(arguments: dict) -> set[str]:
    allowed = {_norm(arguments.get(k)) for k in ("white", "black", "arbiter")}
    for key in ("white_team", "black_team"):  # a relay member creates too (#280)
        members = arguments.get(key)
        if isinstance(members, list):
            allowed |= {_norm(m) for m in members}
    return allowed


def evaluate(tool: str, arguments: dict, who: str | None, roles: dict | None) -> str | None:
    """Refusal code strict mode would return, or ``None`` if allowed.

    ``roles`` : see :func:`_game_roles` ; ``None`` when the call names no
    existing game (the handler then answers GAME_NOT_FOUND by itself).
    """
    if tool in PUBLIC_TOOLS:
        return None
    if who is None:
        return "UNAUTHENTICATED"
    rule = RULES.get(tool)
    if rule is None:
        return None
    if rule == _OWN_ACCOUNT:
        return None if _norm(arguments.get("player")) == who else "NOT_YOUR_ACCOUNT"
    if rule == _CREATOR:
        return None if who in _creator_allowed(arguments) else "NOT_A_PLAYER"
    if roles is None:
        return None
    if rule == _TURN:
        if who in roles["to_move"]:
            return None
        return "NOT_YOUR_TURN" if who in roles["players"] else "NOT_A_PLAYER"
    if rule == _PLAYERS:
        return None if who in roles["players"] else "NOT_A_PLAYER"
    if rule == _CLOCK:
        return None if who in roles["players"] | {roles["arbiter"]} else "NOT_A_PLAYER"
    allowed = roles["players"] | {roles["arbiter"]} | roles["spectators"]
    return None if who in allowed else "NOT_ALLOWED"


def _by_mismatch(who: str, arguments: dict, roles: dict | None) -> bool:
    """True when ``by`` is provided and does not match the token's ``who`` (#268, m5r2)."""
    by = arguments.get("by")
    if by is None:
        return False
    if not isinstance(by, str):
        return True
    if not by.strip():
        return False
    if roles is None and by.strip().lower() in ("white", "black") and arguments.get("game_id"):
        return False  # unknown game : let the handler answer GAME_NOT_FOUND
    by_players = _by_players(by, roles)
    return bool(by_players) and who not in by_players


def _strict_refusal_text(code: str) -> str:
    """French text of a strict-mode refusal : viewer's text for shared codes."""
    return _STRICT_REFUSALS.get(code) or refusals.refusal_text(code)


def enforce(
    tool: str, arguments: dict, headers: Any, games_dir: Path, *, transport: str
) -> dict | None:
    """Strict mode of player authentication (#34 step 3, #268).

    Returns an MCP error payload when the call must be refused, or ``None``
    when it may proceed. Synchronous disk accesses : the MCP server runs it
    in a thread. Never logs the token.
    """
    if auth_mode() != "strict" or tool in PUBLIC_TOOLS:
        return None
    who, auth = _identify(bearer_token(headers), games_dir)
    if auth == "registry_error":
        code: str | None = "REGISTRY_UNREADABLE"
    elif who is None:
        code = "UNAUTHENTICATED"
    else:
        need_roles = tool in RULES or bool(arguments.get("by") and arguments.get("game_id"))
        roles = _game_roles(arguments.get("game_id"), games_dir) if need_roles else None
        code = evaluate(tool, arguments, who, roles)
        if code is None and _by_mismatch(who, arguments, roles):
            code = "BY_MISMATCH"
    if code is None:
        return None
    log.warning(
        "mcp strict %s refused (%s) : %s (caller=%s, transport=%s)",
        tool,
        arguments.get("game_id"),
        code,
        who,
        transport,
    )
    return {"status": "error", "code": code, "reason": _strict_refusal_text(code)}


def _identify(token: str | None, games_dir: Path) -> tuple[str | None, str]:
    """``(player_id, auth)`` with ``auth`` in missing / invalid / ok / registry_error."""
    if token is None:
        return None, "missing"
    try:
        who = registry.verify_token(games_dir, token)
    except registry.RegistryError:
        return None, "registry_error"
    return (who, "ok") if who else (None, "invalid")


def authorize_move(
    headers: Any, state: Any, games_dir: Path, tool: str = "chess_play_move"
) -> tuple[str | None, str | None]:
    """``(player_id, refusal_code)`` for a viewer action on the loaded ``state``.

    Strict check used by the viewer's endpoints, under the rule of the MCP
    ``tool`` they mirror : ``chess_play_move`` (#34, the token's player must
    be the one to move) or ``chess_resign`` (either player of the game).
    ``refusal_code`` is ``None`` when the action may proceed, else one of
    ``UNAUTHENTICATED``, ``REGISTRY_UNREADABLE``, ``NOT_YOUR_TURN``,
    ``NOT_A_PLAYER``.
    """
    who, auth = _identify(bearer_token(headers), games_dir)
    if auth == "registry_error":
        return None, "REGISTRY_UNREADABLE"
    return who, evaluate(tool, {}, who, roles_of(state))


def observe(
    tool: str, arguments: dict, headers: Any, games_dir: Path, *, transport: str
) -> dict | None:
    """Record what strict mode would decide for this call ; never raises.

    Returns the verdict (for tests), written to the journal unless it is an
    allowed read (#65), or ``None`` when the mode is ``off`` or the
    observation itself failed. Synchronous disk accesses : the MCP server
    runs it in a thread (#65).
    """
    if auth_mode() != "observe":
        return None
    try:
        who, auth = _identify(bearer_token(headers), games_dir)
        roles = _game_roles(arguments.get("game_id"), games_dir) if tool in RULES else None
        code = "REGISTRY_UNREADABLE" if auth == "registry_error" else None
        code = code or evaluate(tool, arguments, who, roles)
        by = arguments.get("by")
        by_players = _by_players(by, roles)
        entry = {
            "ts": datetime.now(UTC).isoformat(timespec="seconds"),
            "transport": transport,
            "tool": tool,
            "game_id": arguments.get("game_id"),
            "caller": who,
            "auth": auth,
            "by": by if isinstance(by, str) else None,
            "by_matches": None if who is None or not by_players else who in by_players,
            "verdict": "would_refuse" if code else "allow",
            "code": code,
        }
        if code is None and tool not in RULES and entry["by_matches"] is not False:
            return entry  # an allowed read : not journaled (#65)
        _append(registry.registry_path(games_dir).parent / OBSERVATIONS_FILENAME, entry)
        return entry
    except Exception as exc:  # noqa: BLE001 — observing must never break a call
        log.warning("auth observation failed for %s : %s", tool, exc)
        return None


def _append(path: Path, entry: dict) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with _atomic.locked(path):
        if path.exists() and path.stat().st_size >= MAX_JOURNAL_BYTES:
            os.replace(path, path.with_name(path.name + ".1"))
            _atomic.fsync_dir(path.parent)  # the rotation itself (#252)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
