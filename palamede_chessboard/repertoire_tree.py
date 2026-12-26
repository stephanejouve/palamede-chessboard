"""The repertoire as a tree to read : the discovery mode (#407, PR 1).

``GET /api/me/repertoire/{color}/tree`` : every move of the stored PGN with
the position it leads to, its comment and its shapes, nested as the
variations are. The viewer walks it without playing : nothing is asked,
nothing is judged, the review's progress is not touched.

* ``comment`` : the PGN's text, before and after the move, without its
  commands (``[%cal …]``, ``[%csl …]``, any ``[%…]`` left) ; the arrows and
  squares come apart as ``shapes`` (:mod:`palamede_chessboard.shapes`).
* ``glyph`` : the symbol of the move's annotation (``!``, ``?``, ``!?``…).
* ``opening`` : the ECO code and name of the position (:mod:`.openings`),
  ``None`` where the table does not know it ; the viewer names the line
  shown by the last one met on it.
* ``chapters`` : the study chapters whose line ends on the move
  (:mod:`.repertoire_chapters`) ; the viewer names the line shown by them.
* ``avoid`` : a move of the repertoire's side marked as a mistake (``$2``,
  ``$4``, ``$6``) : a counter-example kept to be read, never asked in a
  review (:data:`palamede_chessboard.repertoire_review.BAD_NAGS`). An
  opponent's mistake is not one : it is the line that punishes it.
"""

from __future__ import annotations

import io
import re

import chess
import chess.pgn

from palamede_chessboard import repertoire_chapters
from palamede_chessboard.openings import named
from palamede_chessboard.repertoire_review import BAD_NAGS
from palamede_chessboard.shapes import shapes_of

#: A comment's commands : ``[%cal …]``, ``[%csl …]``, ``[%clk …]``…
COMMANDS = re.compile(r"\[%[^\]]*\]")
#: The usual move annotations ($1 to $6) and their symbols.
GLYPHS = {1: "!", 2: "?", 3: "!!", 4: "??", 5: "!?", 6: "?!"}


def clean(comment: str) -> str:
    """``comment`` without its commands, spaces collapsed."""
    return " ".join(COMMANDS.sub(" ", comment).split())


def glyph(nags: set[int]) -> str:
    """The symbol of the first usual annotation among ``nags`` ; ``""`` without any."""
    return next((GLYPHS[n] for n in sorted(nags) if n in GLYPHS), "")


def _children(
    node: chess.pgn.GameNode, board: chess.Board, side: chess.Color, root: str
) -> list[dict]:
    """``node``'s variations, the main one first, each with its own below it."""
    out = []
    for child in node.variations:
        mover = board.turn
        san = board.san(child.move)
        board.push(child.move)
        out.append(
            {
                "san": san,
                "uci": child.move.uci(),
                "fen": board.fen(),
                "comment": clean(f"{child.starting_comment} {child.comment}"),
                "shapes": shapes_of(child),
                "glyph": glyph(child.nags),
                "opening": named(board.epd()),
                "chapters": repertoire_chapters.at(child, root),
                "avoid": mover == side and bool(child.nags & BAD_NAGS),
                "children": _children(child, board, side, root),
            }
        )
        board.pop()
    return out


def tree(text: str, color: str) -> dict:
    """The stored PGN ``text`` of ``color`` as a tree, from its starting position.

    Raises:
        ValueError: ``text`` holds no game (a stored repertoire always does).
    """
    game = chess.pgn.read_game(io.StringIO(text))
    if game is None:
        raise ValueError("no game in the repertoire")
    board = game.board()
    root = repertoire_chapters.root_chapter(game)
    return {
        "fen": board.fen(),
        "comment": clean(game.comment),
        "shapes": shapes_of(game),
        "opening": named(board.epd()),
        "chapters": repertoire_chapters.at(game, root),
        "children": _children(game, board, color == "white", root),
    }
