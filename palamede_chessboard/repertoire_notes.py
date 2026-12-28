"""What a study says of each move of a repertoire : its comment and its shapes.

The review (:mod:`.repertoire_review`) plays moves, not nodes : a move is the
pair (position before it, its UCI), keyed by EPD, so a transposition gathers
the notes of every move order reaching it. Each move carries :

* ``comment`` : the PGN's text before and after the move, without its
  commands (``[%cal …]``, ``[%csl …]``, ``[%chapter …]``, any ``[%…]``) ;
* ``shapes`` : its arrows and squares (:func:`.shapes.shapes_of`).

The page shows them once the move is on the board, never while a move is
asked : a study's arrow often shows the move expected (#147, decision of
the owner, 28/12).

No module of the package below this one : :mod:`.repertoire` cleans the
comment of a chapter's introduction with :func:`clean`.
"""

from __future__ import annotations

import io
import re
from functools import lru_cache

import chess
import chess.pgn

from palamede_chessboard.shapes import shapes_of

#: A comment's commands : ``[%cal …]``, ``[%csl …]``, ``[%clk …]``, ``[%chapter …]``…
COMMANDS = re.compile(r"\[%[^\]]*\]")


def clean(comment: str) -> str:
    """``comment`` without its commands, spaces collapsed."""
    return " ".join(COMMANDS.sub(" ", comment).split())


def _gather(notes: dict[tuple[str, str], dict], key: tuple[str, str], node: chess.pgn.GameNode):
    said = clean(f"{node.starting_comment} {node.comment}")
    drawn = shapes_of(node)
    note = notes.setdefault(key, {"comment": "", "shapes": []})
    if said and said not in note["comment"]:
        note["comment"] = f"{note['comment']} {said}".strip()
    note["shapes"] += [shape for shape in drawn if shape not in note["shapes"]]


@lru_cache(maxsize=16)
def by_move(text: str) -> dict[tuple[str, str], dict]:
    """(EPD before the move, its UCI) → ``{comment, shapes}``, over the stored PGN ``text``."""
    game = chess.pgn.read_game(io.StringIO(text))
    notes: dict[tuple[str, str], dict] = {}
    if game is None:
        return notes
    stack: list[tuple[chess.pgn.GameNode, chess.Board]] = [(game, game.board())]
    while stack:
        node, board = stack.pop()
        for child in node.variations:
            _gather(notes, (board.epd(), child.move.uci()), child)
            after = board.copy(stack=False)
            after.push(child.move)
            stack.append((child, after))
    return notes


def of_move(notes: dict[tuple[str, str], dict], board: chess.Board, uci: str) -> dict:
    """The notes of ``uci`` from ``board`` : ``{comment, shapes}``, empty for a move the study does not hold."""
    note = notes.get((board.epd(), uci))
    return (
        {"comment": note["comment"], "shapes": list(note["shapes"])}
        if note
        else {
            "comment": "",
            "shapes": [],
        }
    )
