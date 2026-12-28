"""OpenAPI schemas of the repertoire's reads (#407) : the tree, the lines, a position.

Split from :mod:`.openapi_repertoire`, which merges them into its ``SCHEMAS``.
"""

from __future__ import annotations

from palamede_chessboard.viewer.openapi_schemas import _obj, ref

_COLOR = {"type": "string", "enum": ["white", "black"]}
_NODE_KEYS = [
    "san",
    "uci",
    "fen",
    "comment",
    "shapes",
    "glyph",
    "opening",
    "chapters_ending",
    "avoid",
    "children",
]
_COUNTS = {k: {"type": "integer"} for k in ("positions", "new", "due", "waiting", "mastered")}
_LINE_KEYS = [
    "moves",
    "plies",
    "end_comment",
    "chapters",
    "opening",
    "positions",
    "new",
    "due",
    "waiting",
    "mastered",
]
#: The ECO code and name of a position or a line (table Lichess, CC0) ; null where unknown.
OPENING = {
    "anyOf": [
        _obj(
            {
                "eco": {"type": "string", "description": "« B12 »"},
                "name": {
                    "type": "string",
                    "description": "en anglais, tel que la table le donne : « Caro-Kann Defense: Advance Variation »",
                },
            },
            ["eco", "name"],
        ),
        {"type": "null"},
    ]
}
_STATUS = {"type": ["string", "null"], "enum": ["new", "due", "waiting", "mastered", None]}
_ROLE = {"type": "string", "enum": ["repertoire", "avoid", "reply", "trap"]}
_STRUCTURE = _obj(
    {
        "key": {"type": "string"},
        "name": {"type": "string"},
        "owner": _COLOR,
        "plans": _obj(
            {c: {"type": "array", "items": {"type": "string"}} for c in ("white", "black")},
            ["white", "black"],
        ),
    },
    ["key", "name", "owner", "plans"],
)

#: The review's queue, chapter by chapter (#147, step 2b) : what « réviser ce chapitre » offers.
REVIEW_CHAPTERS = {
    "type": "array",
    "items": _obj(
        {
            "name": {"type": "string", "description": "le titre du chapitre d'étude"},
            **{k: {"type": "integer"} for k in ("positions", "new", "due", "waiting", "mastered")},
        },
        ["name", "positions", "new", "due", "waiting", "mastered"],
    ),
    "description": "la file par chapitre d'étude, dans l'ordre de l'arbre",
}
#: The study chapters (the PGN's titles) of a line's end, or of the lines through a position.
CHAPTERS = {"type": "array", "items": {"type": "string"}}

SCHEMAS: dict[str, dict] = {
    "RepertoireChapters": _obj(
        {
            "color": _COLOR,
            "review": _obj(
                {
                    "color": _COLOR,
                    "version": {"type": "string"},
                    "positions": {"type": "integer"},
                    **{k: {"type": "integer"} for k in ("new", "due", "waiting", "mastered")},
                    "up_to_date": {"type": "boolean"},
                    "next_due": {"type": ["string", "null"], "format": "date"},
                    "chapters": REVIEW_CHAPTERS,
                },
                [
                    "color",
                    "version",
                    "positions",
                    "new",
                    "due",
                    "waiting",
                    "mastered",
                    "up_to_date",
                    "next_due",
                    "chapters",
                ],
            ),
            "lines": {
                "type": "array",
                "items": _obj(
                    {
                        "moves": {"type": "string", "description": "« 1. e4 c6 2. d4 d5 … »"},
                        "plies": {"type": "integer"},
                        "end_comment": {"type": "string", "description": "sans les balises `[%…]`"},
                        "chapters": {
                            **CHAPTERS,
                            "description": "le titre du chapitre d'étude qui finit là",
                        },
                        "opening": OPENING,
                        **_COUNTS,
                    },
                    _LINE_KEYS,
                ),
            },
            "truncated": {"type": "boolean"},
        },
        ["color", "review", "lines", "truncated"],
    ),
    "RepertoireExplain": _obj(
        {
            "color": _COLOR,
            "fen": {"type": "string"},
            "in_repertoire": {"type": "boolean"},
            "transpositions": {"type": "integer"},
            "player_to_move": {"type": "boolean"},
            "comments": {"type": "array", "items": {"type": "string"}},
            "moves": {
                "type": "array",
                "items": _obj(
                    {
                        "san": {"type": "string"},
                        "uci": {"type": "string"},
                        "glyph": {"type": "string"},
                        "role": _ROLE,
                        "comment": {"type": "string"},
                    },
                    ["san", "uci", "glyph", "role", "comment"],
                ),
            },
            "review": _STATUS,
            "opening": OPENING,
            "chapters": {**CHAPTERS, "description": "les chapitres des lignes qui y passent"},
            "structures": {"type": "array", "items": _STRUCTURE},
        },
        [
            "color",
            "fen",
            "in_repertoire",
            "transpositions",
            "player_to_move",
            "comments",
            "moves",
            "review",
            "opening",
            "chapters",
            "structures",
        ],
    ),
    "RepertoireNode": _obj(
        {
            "san": {"type": "string"},
            "uci": {"type": "string"},
            "fen": {"type": "string", "description": "la position après le coup"},
            "comment": {"type": "string", "description": "sans les balises `[%…]`"},
            "shapes": {"type": "array", "items": ref("Shape")},
            "glyph": {"type": "string", "description": "`!`, `?`, `!!`, `??`, `!?`, `?!` ou vide"},
            "opening": OPENING,
            "chapters_ending": {
                **CHAPTERS,
                "description": "les chapitres dont la ligne finit sur ce coup (pas ceux qui y passent)",
            },
            "avoid": {"type": "boolean", "description": "contre-exemple du camp du répertoire"},
            "children": {"type": "array", "items": ref("RepertoireNode")},
        },
        _NODE_KEYS,
    ),
    "RepertoireTree": _obj(
        {
            "color": _COLOR,
            "version": {"type": "string"},
            "tree": _obj(
                {
                    "fen": {"type": "string", "description": "la position de départ"},
                    "comment": {"type": "string"},
                    "shapes": {"type": "array", "items": ref("Shape")},
                    "opening": OPENING,
                    "chapters_ending": CHAPTERS,
                    "children": {"type": "array", "items": ref("RepertoireNode")},
                },
                ["fen", "comment", "shapes", "opening", "chapters_ending", "children"],
            ),
        },
        ["color", "version", "tree"],
    ),
}
