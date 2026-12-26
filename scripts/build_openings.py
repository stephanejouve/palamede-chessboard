"""Build ``palamede_chessboard/data/openings.tsv`` from Lichess's opening table.

The source : https://github.com/lichess-org/chess-openings (CC0-1.0), files
``a.tsv`` to ``e.tsv`` (``eco``, ``name``, ``pgn``). Each line is replayed to
its position's EPD, so the server looks a position up without replaying
anything. Two lines reaching the same position (a transposition) keep the
one with fewer moves ; at equal length, the first in the source's order.

Usage : ``python scripts/build_openings.py <dir of a.tsv … e.tsv> <commit>``
"""

from __future__ import annotations

import csv
import io
import sys
from pathlib import Path

import chess.pgn

OUT = Path(__file__).resolve().parent.parent / "palamede_chessboard" / "data" / "openings.tsv"


def _epd(pgn: str) -> tuple[str, int]:
    game = chess.pgn.read_game(io.StringIO(pgn))
    if game is None or game.errors:
        raise ValueError(f"unreadable line : {pgn}")
    board = game.end().board()
    return board.epd(), board.ply()


def build(source: Path, commit: str) -> int:
    kept: dict[str, tuple[int, str, str]] = {}
    for letter in "abcde":
        with (source / f"{letter}.tsv").open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle, delimiter="\t"):
                epd, plies = _epd(row["pgn"])
                if epd not in kept or plies < kept[epd][0]:
                    kept[epd] = (plies, row["eco"], row["name"])
    lines = [
        "# Lichess chess-openings (CC0-1.0), https://github.com/lichess-org/chess-openings",
        f"# commit {commit} ; built by scripts/build_openings.py",
        "epd\teco\tname",
    ]
    lines += [f"{epd}\t{eco}\t{name}" for epd, (_, eco, name) in sorted(kept.items())]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(kept)


if __name__ == "__main__":
    print(build(Path(sys.argv[1]), sys.argv[2]), "positions")
