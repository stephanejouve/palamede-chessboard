"""The tree of a study's chapters : walk, clean, cut, find where a FEN starts (#373, 3e).

Helpers of :mod:`palamede_chessboard.repertoire` for the import of a real
Lichess study, without storage nor errors of their own : they only read and
trim python-chess trees.
"""

from __future__ import annotations

import re
from collections.abc import Iterator

import chess
import chess.pgn

from palamede_chessboard.repertoire_notes import clean

#: Technical tags of the comments, dropped at an import ; arrows and squares stay (#395).
TECHNICAL_TAGS = re.compile(r"\[%(?:clk|eval|emt)\s[^\]]*\]")


def nodes(game: chess.pgn.GameNode) -> Iterator[chess.pgn.GameNode]:
    stack = [game]
    while stack:
        node = stack.pop()
        yield node
        stack.extend(node.variations)


def trim(chapter: chess.pgn.Game, max_ply: int) -> int:
    """Clean ``chapter`` for the repertoire (step 3e) ; the plies cut past ``max_ply``.

    The technical tags of the comments go (clocks, evaluations) ; the moves
    past ``max_ply`` (counted from the start of the game, whatever the
    chapter's own start) go too : a study's model game stays an opening.
    """
    cut = 0
    for node in nodes(chapter):
        node.comment = " ".join(TECHNICAL_TAGS.sub("", node.comment).split())
        if node.ply() >= max_ply and node.variations:
            cut += sum(1 for v in node.variations for _ in nodes(v))
            node.variations.clear()
    return cut


def index(tree: chess.pgn.Game) -> dict[str, chess.pgn.GameNode]:
    """Every position of ``tree`` by ``board.epd()`` : where a FEN chapter may start."""
    index: dict[str, chess.pgn.GameNode] = {}
    stack: list[tuple[chess.pgn.GameNode, chess.Board]] = [(tree, tree.board())]
    while stack:
        node, board = stack.pop()
        index.setdefault(board.epd(), node)
        for child in node.variations:
            after = board.copy(stack=False)
            after.push(child.move)
            stack.append((child, after))
    return index


def target(tree: chess.pgn.Game, chapter: chess.pgn.Game) -> chess.pgn.GameNode | None:
    """Where ``chapter`` grafts : the start, or the position its FEN names (step 3e)."""
    start = chapter.board()
    if start.fen() == chess.STARTING_FEN:
        return tree
    return index(tree).get(start.epd())


def held(target: chess.pgn.GameNode, chapter: chess.pgn.Game) -> int:
    """How many of ``chapter``'s main-line moves the tree under ``target`` already holds."""
    node: chess.pgn.GameNode = target
    held = 0
    for move in chapter.mainline_moves():
        found = next((v for v in node.variations if v.move == move), None)
        if found is None:
            break
        node, held = found, held + 1
    return held


def keep_intro(target: chess.pgn.GameNode, chapter: chess.pgn.Game, held: int) -> None:
    """Keep the comment before ``chapter``'s first move (owner's decision, 28/12).

    It goes, before the move, on the first move of the chapter's main line the
    tree did not hold (``held`` moves were already there) : where the
    chapter's own line begins. A chapter adding no main-line move puts it on
    its last one. Its commands go (an arrow of the start position would point
    elsewhere there). Already said on the chapter's path (a chapter imported
    again), it is not said twice.
    """
    intro = clean(chapter.comment)
    moves = list(chapter.mainline_moves())
    if not intro or not moves:
        return
    path = [target]
    for move in moves:
        path.append(next(v for v in path[-1].variations if v.move == move))
    if any(intro in f"{node.starting_comment} {node.comment}" for node in path):
        return
    anchor = path[min(held, len(moves) - 1) + 1]
    anchor.starting_comment = f"{anchor.starting_comment} {intro}".strip()
