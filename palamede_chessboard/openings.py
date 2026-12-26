"""The name of an opening : ECO code and name, by position.

The table is Lichess's (https://github.com/lichess-org/chess-openings,
CC0-1.0), built into ``data/openings.tsv`` by ``scripts/build_openings.py`` :
one position (EPD) per line, with its ECO code and its name, in English as
the source gives it (« Caro-Kann Defense: Advance Variation »).

A line is named as Lichess names a game : by the **last** position on it
that the table knows. Looking positions up rather than move orders, a
transposition gets the name of the position it reaches. A line that leaves
the table keeps the last name met ; one that never meets it has none.
"""

from __future__ import annotations

from collections.abc import Iterable
from functools import cache
from pathlib import Path

import chess

TABLE = Path(__file__).resolve().parent / "data" / "openings.tsv"


@cache
def _table() -> dict[str, tuple[str, str]]:
    """EPD → (ECO, name), read once."""
    table: dict[str, tuple[str, str]] = {}
    with TABLE.open(encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("#") or line.startswith("epd\t"):
                continue
            epd, eco, name = line.rstrip("\n").split("\t")
            table[epd] = (eco, name)
    return table


def named(epd: str) -> dict | None:
    """``{eco, name}`` of the position ``epd`` ; ``None`` when the table does not know it."""
    found = _table().get(epd)
    return {"eco": found[0], "name": found[1]} if found else None


def last_named(epds: Iterable[str]) -> dict | None:
    """The name of the last position of ``epds`` the table knows : a line's name."""
    name = None
    for epd in epds:
        name = named(epd) or name
    return name


def along(fens: Iterable[str]) -> list[dict | None]:
    """The name of the line up to each position of ``fens`` : the page's trail, ply by ply.

    Raises:
        ValueError: a FEN is not a position.
    """
    names: list[dict | None] = []
    name = None
    for fen in fens:
        name = named(chess.Board(fen).epd()) or name
        names.append(name)
    return names


def of_board(board: chess.Board) -> dict | None:
    """The name of the line ``board`` was played along (its move stack), from its root."""
    replay = board.root()
    epds = [replay.epd()]
    for move in board.move_stack:
        replay.push(move)
        epds.append(replay.epd())
    return last_named(epds)
