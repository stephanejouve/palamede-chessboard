"""MCP tool schemas : game creation, state, listing and Elo.

Part of :data:`palamede_chessboard._mcp_tool_schemas.TOOL_SCHEMAS`
(#46 : split by tool family to stay under the 500-line module budget).
"""

from __future__ import annotations

from mcp.types import Tool

from palamede_chessboard.chess_elo import PROVISIONAL_GAMES
from palamede_chessboard.viewer.games_query import DEFAULT_LIMIT, MAX_LIMIT

SCHEMAS: list[Tool] = [
    Tool(
        name="chess_create_game",
        description=(
            "Create a new game with player/arbiter/time-control schema. "
            "Returns the initial state. Fails if game_id already exists. "
            "Requires an arbiter : either the ``arbiter`` field is set to "
            "an IA agent id, or a local arbiter daemon must have published "
            "its pidfile in the games dir."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "game_id": {
                    "type": "string",
                    "description": "Unique short id (^[a-zA-Z0-9_.-]{1,64}$)",
                },
                "white": {"type": "string"},
                "black": {"type": "string"},
                "arbiter": {
                    "type": "string",
                    "description": (
                        "IA agent id responsible for arbitration (any "
                        "non-empty string). If omitted, a running local "
                        "arbiter daemon must have claimed the games dir."
                    ),
                },
                "spectators": {"type": "array", "items": {"type": "string"}},
                "white_team": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": (
                        "Relay game (#280) : registry ids of the players who hold "
                        "white, humans and agents mixed ; ``white`` stays the "
                        "team's name. Set at creation only, never changed."
                    ),
                },
                "black_team": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Relay game (#280) : like ``white_team``, for black.",
                },
                "event": {"type": "string"},
                "site": {"type": "string"},
                "round": {"type": "string", "default": "1"},
                "time_control": {
                    "type": "object",
                    "properties": {
                        "format": {"type": "string"},
                        "start_seconds": {"type": "integer"},
                        "increment_seconds": {"type": "integer"},
                    },
                },
                "annotator": {"type": "string"},
                "opening": {"type": "string"},
                "eco": {"type": "string"},
                "starting_fen": {"type": "string", "description": "Optional FEN override"},
                "rated": {
                    "type": "boolean",
                    "default": True,
                    "description": (
                        "Elo perimeter (default true). Pass false for test, "
                        "exercise or friendly games : no ``[Rated]`` header is "
                        "written, so the game stays out of chess_get_elo, "
                        "/api/elo and the matchmaking busy check. Strict JSON "
                        'boolean only (a string like ``"false"`` is refused).'
                    ),
                },
            },
            "required": ["game_id", "white", "black"],
        },
    ),
    Tool(
        name="chess_create_lesson",
        description=(
            "Open a lesson (#323) between two registered players : the server "
            "gives the id ``cours.<theme>.<white>-<black>.<YYYYMMDD>-<NN>``, "
            'writes ``[Mode "cours"]``, no clock, unrated. The same operation '
            "as ``POST /api/lessons`` (viewer, Tablier), with the same refusals. "
            "Requires an arbiter, like ``chess_create_game``."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "theme": {
                    "type": "string",
                    "description": "Opening or motif, a-z, 0-9 and dashes, 24 max (``italienne``)",
                },
                "white": {"type": "string"},
                "black": {"type": "string"},
                "arbiter": {"type": "string"},
            },
            "required": ["theme", "white", "black"],
        },
    ),
    Tool(
        name="chess_view_state",
        description="Read-only snapshot of a game (metadata, FEN, ply, history, result).",
        inputSchema={
            "type": "object",
            "properties": {"game_id": {"type": "string"}},
            "required": ["game_id"],
        },
    ),
    Tool(
        name="chess_list_games",
        description=(
            "Enumerate games available on the shared board, mirroring "
            "``GET /api/games`` (#267). Returns ``in_progress`` (all "
            "matching games still at ``*``, never paged) and ``completed`` "
            "(one ``offset``/``limit`` page of matching finished games) "
            "with ``completed_total`` and ``has_more``, each entry "
            "(game_id, white, black, result, ply, turn, is_game_over, "
            "mtime, rated, date) sorted by mtime desc. Use ``q`` for a "
            "case-insensitive substring match on game_id/white/black, "
            "``player`` for an identity filter (normalised via "
            "``normalize_identity``), ``exercises=false`` to hide finished "
            "unrated games, and ``active_only=true`` to drop finished "
            "games altogether. Malformed PGN files are skipped."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "maxLength": 64,
                    "default": "",
                    "description": (
                        "Case-insensitive substring matched against game_id, white or black."
                    ),
                },
                "player": {
                    "type": "string",
                    "maxLength": 64,
                    "default": "",
                    "description": (
                        "Keep only games where white or black matches "
                        "this player identity (normalised via "
                        "``normalize_identity``)."
                    ),
                },
                "exercises": {
                    "type": "boolean",
                    "default": True,
                    "description": (
                        "Include finished unrated games (default true). "
                        "Pass false to hide them while keeping active "
                        "exercises visible."
                    ),
                },
                "limit": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": MAX_LIMIT,
                    "default": DEFAULT_LIMIT,
                    "description": (
                        f"Maximum finished games per page (0..{MAX_LIMIT}, "
                        f"default {DEFAULT_LIMIT}). Does not page "
                        "in-progress games."
                    ),
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                    "description": "Offset into the matching finished games.",
                },
                "active_only": {
                    "type": "boolean",
                    "default": False,
                    "description": (
                        "Keep only games whose result is still ``*`` "
                        "(``completed`` is empty, ``completed_total`` is 0)."
                    ),
                },
            },
        },
    ),
    Tool(
        name="chess_get_elo",
        description=(
            "Return current Elo ratings computed from the PGNs on the "
            "shared board. By default rebuilds from scratch (source "
            "of truth = PGN headers), then refreshes the "
            "``ratings.json`` cache side-car. Pass ``cache_only=true`` "
            "for a read-only lookup that returns ``null`` if the cache "
            "is missing. Pass ``player`` to narrow the response to one "
            "entry. Pass ``include_history=true`` to get the per-game "
            "update trail (useful for post-mortem). K-factor : 40 "
            f"provisional for the first {PROVISIONAL_GAMES} games, "
            "then 20 (FIDE standard)."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "player": {
                    "type": "string",
                    "description": (
                        "Narrow the response to one player's rating. "
                        "Normalised via ``normalize_identity`` (strip "
                        "+ lower + alias table), so ``Leader`` / "
                        "``devleader`` / ``LEADER`` all map to "
                        "``leader``."
                    ),
                },
                "cache_only": {
                    "type": "boolean",
                    "default": False,
                    "description": (
                        "Skip the rebuild and read ``ratings.json`` as-"
                        "is. Returns ``cache_hit=false`` + empty "
                        "``players`` if the cache is missing."
                    ),
                },
                "include_history": {
                    "type": "boolean",
                    "default": False,
                    "description": (
                        "Include the ``history`` list (per-game Elo "
                        "deltas with k-factor and before/after)."
                    ),
                },
            },
        },
    ),
]
