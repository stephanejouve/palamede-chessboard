"""Arrows and coloured squares of a PGN, for the board (#395).

Lichess studies and annotated analyses draw on the board through tags in
the comments : ``[%cal Gc8f5,Ye7e6]`` (arrows) and ``[%csl Rf5,Ge4]``
(squares), the letter being the colour (``G`` green, ``R`` red, ``Y``
yellow, ``B`` blue). python-chess decodes them (``node.arrows()``, a square
being an arrow whose tail is its head) ; here they become the shapes
chessground draws (``drawable.autoShapes``) :

* an arrow : ``{"orig": "c8", "dest": "f5", "brush": "green"}`` ;
* a square : ``{"orig": "f5", "brush": "red"}``.

A shape belongs to the position **after** the move whose comment carries
it, like on Lichess ; the comment before the first move (the game's own)
draws on the starting position.
"""

from __future__ import annotations

import io

import chess
import chess.pgn

#: python-chess colour names → chessground brushes (its defaults have the same names).
BRUSHES = {"green": "green", "red": "red", "yellow": "yellow", "blue": "blue"}


def shapes_of(node: chess.pgn.GameNode) -> list[dict[str, str]]:
    """The shapes drawn by ``node``'s comment, in their order ; ``[]`` without any."""
    shapes: list[dict[str, str]] = []
    for arrow in node.arrows():
        shape = {"orig": chess.square_name(arrow.tail)}
        if arrow.head != arrow.tail:
            shape["dest"] = chess.square_name(arrow.head)
        shape["brush"] = BRUSHES.get(arrow.color, "green")
        shapes.append(shape)
    return shapes


def mainline_shapes(text: str) -> list[list[dict[str, str]]]:
    """Per ply of the main line, from the start (ply 0), the shapes of that position.

    One list per position : as long as the main line plus one. An unreadable
    PGN draws nothing (``[]``) : the shapes never stop a game from showing.
    """
    game = chess.pgn.read_game(io.StringIO(text))
    if game is None:
        return []
    return [shapes_of(game)] + [shapes_of(node) for node in game.mainline()]


def with_shapes(positions: list[dict], shapes: list[list[dict[str, str]]]) -> list[dict]:
    """``positions`` (one dict per ply) with their ``shapes``, ``[]`` past the known ones."""
    return [{**p, "shapes": shapes[i] if i < len(shapes) else []} for i, p in enumerate(positions)]
