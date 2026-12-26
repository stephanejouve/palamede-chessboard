"""Schemas of the coach's repertoire tools (#407, PR 3) : the token's player's only."""

from __future__ import annotations

from mcp.types import Tool

_COLOR = {"type": "string", "enum": ["white", "black"], "description": "la couleur du répertoire"}

SCHEMAS: list[Tool] = [
    Tool(
        name="chess_list_repertoire_chapters",
        description=(
            "The lines of the caller's repertoire for a colour (the token's player : no player "
            "argument), each with its moves, the comment where it ends, the study chapter it closes "
            "(chapters), its opening's ECO code and name, and how many of its positions are new, due or mastered in the review. Refused "
            "without a valid token."
        ),
        inputSchema={
            "type": "object",
            "properties": {"color": _COLOR},
            "required": ["color"],
        },
    ),
    Tool(
        name="chess_explain_repertoire_position",
        description=(
            "What the caller's repertoire holds on a position : its comments, the moves that "
            "follow it (role : repertoire, avoid = the player's counter-example, reply, trap = "
            "an opponent's mistake the line punishes), its review state, its opening's ECO code and name, the "
            "study chapters of the lines through it, and its pawn structures with their typical plans. To explain the ideas of a line. Refused "
            "without a valid token."
        ),
        inputSchema={
            "type": "object",
            "properties": {"color": _COLOR, "fen": {"type": "string", "maxLength": 120}},
            "required": ["color", "fen"],
        },
    ),
]
