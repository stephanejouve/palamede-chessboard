"""Schemas of the coach tools (#265) : exercises, progress and reports.

Identity comes from the Bearer token only (no ``player`` argument), like the
HTTP ``/api/coach/*`` endpoints (#95, #264).
"""

from __future__ import annotations

from mcp.types import Tool

from palamede_chessboard.coach.store import EXERCISE_STATES

SCHEMAS: list[Tool] = [
    Tool(
        name="chess_coach_exercises",
        description=(
            "The caller's coach exercises (GET /api/coach/exercises, #265) : identity comes "
            "from the Bearer token only, never a parameter. Solutions are hidden until an "
            "exercise is solved. Optional ``state`` filters by state. Refused without a valid "
            "token."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "state": {
                    "type": "string",
                    "enum": list(EXERCISE_STATES),
                    "description": "filtrer par état de l'exercice",
                },
            },
        },
    ),
    Tool(
        name="chess_coach_start",
        description=(
            "Start one of the caller's coach exercises (POST /api/coach/exercises/{id}/start, "
            "#265) : opens an unrated ``exo.*`` game on the exercise's position and returns "
            "``game_id`` and ``exercise`` (no solution before solved). Idempotent on an "
            "untouched open game ; closes any other open exercise. Refused without a valid "
            "token or while a live game goes through the position."
        ),
        inputSchema={
            "type": "object",
            "properties": {"exercise_id": {"type": "string"}},
            "required": ["exercise_id"],
        },
    ),
    Tool(
        name="chess_coach_answer",
        description=(
            "Answer an ``attacked`` coach exercise (POST /api/coach/exercises/{id}/answer, "
            "#265) with the squares of the pieces en prise (a1..h8, at most 16). Returns "
            "``exercise`` (solution hidden until solved cleanly). Refused without a valid "
            "token or while a live game goes through the position."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "exercise_id": {"type": "string"},
                "squares": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 16,
                    "description": "cases des pièces en prise (a1 à h8, 16 au plus)",
                },
            },
            "required": ["exercise_id", "squares"],
        },
    ),
    Tool(
        name="chess_coach_progress",
        description=(
            "The caller's coach progress (GET /api/coach/progress, #265) : mistakes in recent "
            "games, per-motif exercise counts, next suggested exercise, queue and reminder ; "
            "no position nor solution. Identity from the Bearer token only. Refused without "
            "a valid token."
        ),
        inputSchema={"type": "object", "properties": {}},
    ),
    Tool(
        name="chess_coach_report",
        description=(
            "The coach diagnosis report of a game (GET /api/coach/reports/{game_id}, #265). "
            "Reserved to the game's players and arbiter (from the Bearer token). Refused "
            "without a valid token."
        ),
        inputSchema={
            "type": "object",
            "properties": {"game_id": {"type": "string"}},
            "required": ["game_id"],
        },
    ),
]
