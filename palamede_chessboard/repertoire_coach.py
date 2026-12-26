"""What the coach can say about a player's repertoire (#407, PR 3).

Two reads, for the coach (MCP) and the page (HTTP) alike, always on the
repertoire of the token's player (#373, #34), never on a name taken from
the request :

* :func:`chapters` : the lines of a colour, from the start to each end of
  line, with what the review knows of them. The chapters of a study are
  merged into one tree at the import (step 3a), each named by a comment
  where its line ends : that comment comes with the line (``end_comment``),
  apart from it the study chapter's name (``chapters``,
  :mod:`.repertoire_chapters`), and the line's opening name from the ECO
  table (:mod:`.openings`).
* :func:`explain` : what the repertoire holds on a position : its comments,
  the moves that follow it (the player's, the counter-examples, the
  opponent's replies and the mistakes they may fall into), the review's
  state of the position, its opening name (the ECO table's, along the first
  move order reaching it), the study chapters of the lines through it and its
  pawn structures (:mod:`.pawn_structures`).
  A position reached by several move orders (a transposition) gathers all
  of them. A position out of the repertoire still gets its structures.

Teaching material read from the PGN : nothing here judges a move nor
calls an engine.
"""

from __future__ import annotations

import io
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import chess
import chess.pgn

from palamede_chessboard import (
    openings,
    pawn_structures,
    repertoire,
    repertoire_chapters,
    repertoire_review,
)
from palamede_chessboard.repertoire_review import BAD_NAGS
from palamede_chessboard.repertoire_tree import clean, glyph

#: The most lines a list gives : a whole study is a few dozen.
MAX_LINES = 200
#: A FEN is under 100 characters ; the bound, the same for HTTP and MCP, keeps a made-up one short.
FEN_MAX = 120


def _game(games_dir: Path, player: str, color: str) -> chess.pgn.Game:
    """The stored repertoire of ``color`` ; :class:`repertoire.NotFound` without one."""
    game = chess.pgn.read_game(io.StringIO(repertoire.read(games_dir, player, color)))
    if game is None:  # a stored repertoire always holds one ; never a crash
        raise repertoire.NotFound(f"Pas de répertoire {color} lisible pour ce joueur")
    return game


def _statuses(games_dir: Path, player: str, color: str, day: date | None) -> tuple[set[str], dict]:
    """The positions asked in a review of ``color`` and each one's state, by EPD."""
    tree = repertoire_review.load(games_dir, player, color)
    items = repertoire_review._items(repertoire_review.state_path(games_dir, player, color), tree)
    stamp = (day or repertoire_review.today()).isoformat()
    asked = tree.questions
    return asked, {epd: repertoire_review._status(items.get(epd), stamp) for epd in asked}


def _numbered(board: chess.Board, san: str, first: bool) -> str:
    """``san`` with its move number : ``12.`` before White's, ``12…`` to open with Black's."""
    if board.turn == chess.WHITE:
        return f"{board.fullmove_number}. {san}"
    return f"{board.fullmove_number}... {san}" if first else san


def _lines(game: chess.pgn.Game) -> Iterator[tuple[list[str], chess.pgn.GameNode, list[str]]]:
    """Each line from the start to an end of line : its moves, its last node, the EPDs on it."""
    stack: list[tuple[chess.pgn.GameNode, chess.Board, list[str], list[str]]] = [
        (game, game.board(), [], [game.board().epd()])
    ]
    while stack:
        node, board, moves, epds = stack.pop()
        if not node.variations:
            yield moves, node, epds
            continue
        for child in reversed(node.variations):  # the main line comes out first
            after = board.copy(stack=False)
            move = _numbered(board, board.san(child.move), not moves)
            after.push(child.move)
            stack.append((child, after, [*moves, move], [*epds, after.epd()]))


def chapters(games_dir: Path, player: str, color: str, *, day: date | None = None) -> dict:
    """The lines of ``color``, each with its moves, end comment and review counts."""
    game = _game(games_dir, player, color)
    root = repertoire_chapters.root_chapter(game)
    asked, status = _statuses(games_dir, player, color, day)
    lines = []
    for moves, end, epds in _lines(game):
        mine = [status[e] for e in dict.fromkeys(epds) if e in asked]
        lines.append(
            {
                "moves": " ".join(moves),
                "plies": len(moves),
                "end_comment": clean(end.comment),
                "chapters": repertoire_chapters.at(end, root),
                "opening": openings.last_named(epds),
                "positions": len(mine),
                **{s: mine.count(s) for s in ("new", "due", "waiting", "mastered")},
            }
        )
    return {
        "color": color,
        "review": repertoire_review.overview(games_dir, player, color, day=day),
        "lines": lines[:MAX_LINES],
        "truncated": len(lines) > MAX_LINES,
    }


def _reaching(game: chess.pgn.Game, epd: str) -> list[chess.pgn.GameNode]:
    """Every node of ``game`` whose position is ``epd`` (one per move order), main line first."""
    found = []
    stack: list[tuple[chess.pgn.GameNode, chess.Board]] = [(game, game.board())]
    while stack:
        node, board = stack.pop()
        if board.epd() == epd:
            found.append(node)
        for child in reversed(node.variations):  # popped in the tree's order
            after = board.copy(stack=False)
            after.push(child.move)
            stack.append((child, after))
    return found


def _role(board: chess.Board, side: chess.Color, nags: set[int]) -> str:
    """``repertoire``, ``avoid`` (the player's counter-example) ; ``reply`` or ``trap`` (the opponent's)."""
    bad = bool(nags & BAD_NAGS)
    if board.turn == side:
        return "avoid" if bad else "repertoire"
    return "trap" if bad else "reply"


def _moves(board: chess.Board, side: chess.Color, nodes: list[chess.pgn.GameNode]) -> list[dict]:
    """The moves that follow the position, once each, in the order of the tree."""
    moves: dict[str, dict] = {}
    for node in nodes:
        for child in node.variations:
            uci = child.move.uci()
            if uci in moves:
                said = clean(child.comment)
                if said and said not in moves[uci]["comment"]:
                    moves[uci]["comment"] = f"{moves[uci]['comment']} {said}".strip()
                continue
            moves[uci] = {
                "san": board.san(child.move),
                "uci": uci,
                "glyph": glyph(child.nags),
                "role": _role(board, side, child.nags),
                "comment": clean(f"{child.starting_comment} {child.comment}"),
            }
    return list(moves.values())


def explain(games_dir: Path, player: str, color: str, fen: str, *, day: date | None = None) -> dict:
    """What the repertoire of ``color`` holds on the position ``fen``.

    Raises:
        ValueError: ``fen`` is not a position.
        repertoire.NotFound: no repertoire of ``color`` for ``player``.
    """
    board = chess.Board(fen)
    epd = board.epd()
    side = color == "white"
    game = _game(games_dir, player, color)
    nodes = _reaching(game, epd)
    asked, status = _statuses(games_dir, player, color, day)
    comments = list(dict.fromkeys(c for c in (clean(n.comment) for n in nodes) if c))
    return {
        "color": color,
        "fen": board.fen(),
        "in_repertoire": bool(nodes),
        "transpositions": len(nodes),
        "player_to_move": board.turn == side,
        "comments": comments,
        "moves": _moves(board, side, nodes),
        "review": status.get(epd) if epd in asked else None,
        "opening": openings.of_board(nodes[0].board()) if nodes else openings.named(epd),
        "chapters": list(repertoire_chapters.of_game(game).get(epd, ())),
        "structures": pawn_structures.structures(board.fen()),
    }
