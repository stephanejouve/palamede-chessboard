"""Schemas of the board annotations tools (#395, PR 2) : shapes a coach draws."""

from __future__ import annotations

from mcp.types import Tool

_SHAPE = {
    "type": "object",
    "properties": {
        "orig": {"type": "string", "description": "square (a1 … h8) ; alone : a coloured square"},
        "dest": {"type": "string", "description": "arrow head (a1 … h8) ; absent for a square"},
        "brush": {"type": "string", "enum": ["green", "red", "yellow", "blue"]},
    },
    "required": ["orig", "brush"],
}

SCHEMAS: list[Tool] = [
    Tool(
        name="chess_set_board_annotations",
        description=(
            "Draw arrows and coloured squares on one position of a game, for the viewer, outside "
            "the PGN (coaching). Replaces the shapes of that ply ; an empty list removes them."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "game_id": {"type": "string"},
                "ply": {"type": "integer", "minimum": 0},
                "shapes": {"type": "array", "items": _SHAPE, "maxItems": 64},
            },
            "required": ["game_id", "ply", "shapes"],
        },
    ),
    Tool(
        name="chess_clear_board_annotations",
        description="Erase the shapes drawn on one ply of a game, or on all of them.",
        inputSchema={
            "type": "object",
            "properties": {
                "game_id": {"type": "string"},
                "ply": {"type": "integer", "minimum": 0, "description": "absent : every ply"},
            },
            "required": ["game_id"],
        },
    ),
    Tool(
        name="chess_get_board_annotations",
        description="The shapes drawn on a game, by ply.",
        inputSchema={
            "type": "object",
            "properties": {"game_id": {"type": "string"}},
            "required": ["game_id"],
        },
    ),
]
