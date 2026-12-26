"""The study chapters of a repertoire : which chapter a line, a position belongs to.

At an import, the chapters of a study are merged into one tree
(:mod:`.repertoire`) ; each chapter's name is kept where its main line
ends, as a PGN command apart from the comment's text :
``[%chapter Caro-Kann: Avance]``. The comment shown leaves it out like any
``[%…]`` (:func:`.repertoire_tree.clean`) ; the name comes apart here.

* A line's chapter : the names on its last node.
* A single game stored as sent keeps its headers instead : its own lines,
  left without a name, are named by them (its ``Event``, else ECO and
  opening), and so are they after other chapters are added to it.
* A position's chapters : the names of every line going through it, in the
  tree's order (a transposition gathers all its move orders). The deeper
  the position, the fewer : at a line's end, its own chapter only.

A repertoire imported before the command keeps its names as plain text in
the comments : still read there, but not as chapters, until imported again.
"""

from __future__ import annotations

import re
from functools import lru_cache

import chess
import chess.pgn

from palamede_chessboard import repertoire

#: A chapter's name where its line ends (:func:`repertoire.chapter_mark`).
MARK = re.compile(r"\[%chapter ([^\]]*)\]")
#: The ``Event`` of a merged tree (:func:`repertoire._new_tree`) : not a chapter's name.
MERGED = re.compile(r"Répertoire \(\d+ chapitres?\)")


def root_chapter(game: chess.pgn.Game) -> str:
    """The name a single game stored as sent gives its own lines ; ``""`` for a merged tree."""
    if MERGED.fullmatch(game.headers.get("Event", "")):
        return ""
    return repertoire.label(game)


def at(node: chess.pgn.GameNode, root: str) -> list[str]:
    """The chapters ending on ``node`` : its marks, else ``root`` for an unnamed end of line."""
    names = [name.strip() for name in MARK.findall(node.comment) if name.strip()]
    if not names and not node.variations and root:
        return [root]
    return list(dict.fromkeys(names))


def _below(
    node: chess.pgn.GameNode, board: chess.Board, root: str, out: dict[str, list[str]]
) -> list[str]:
    found = dict.fromkeys(at(node, root))
    for child in node.variations:
        board.push(child.move)
        found.update(dict.fromkeys(_below(child, board, root, out)))
        board.pop()
    epd = board.epd()
    out[epd] = list(dict.fromkeys([*out.get(epd, []), *found]))
    return list(found)


def of_game(game: chess.pgn.Game) -> dict[str, tuple[str, ...]]:
    """EPD → the chapters of every line going through the position, in the tree's order."""
    out: dict[str, list[str]] = {}
    _below(game, game.board(), root_chapter(game), out)
    return {epd: tuple(names) for epd, names in out.items()}


@lru_cache(maxsize=16)
def by_position(text: str) -> dict[str, tuple[str, ...]]:
    """:func:`of_game` of a stored repertoire, kept for the review's steps."""
    return of_game(repertoire.parse(text))
