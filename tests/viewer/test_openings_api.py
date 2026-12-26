"""POST /api/openings : the opening's name along a line, ply by ply (#147)."""

from __future__ import annotations

import chess
import pytest
from fastapi.testclient import TestClient

from palamede_chessboard import openings


def _fens(sans: str) -> list[str]:
    board = chess.Board()
    fens = [board.fen()]
    for san in sans.split():
        board.push_san(san)
        fens.append(board.fen())
    return fens


def test_each_position_gets_the_line_s_name_up_to_it(client: TestClient) -> None:
    got = client.post("/api/openings", json={"fens": _fens("e4 c6 d4 d5 exd5 cxd5 c4 Nf6")})
    assert got.status_code == 200, got.text
    names = [o["name"] if o else None for o in got.json()["openings"]]
    assert names[0] is None  # the start
    assert names[1] == "King's Pawn Game" and names[2] == "Caro-Kann Defense"
    assert names[7] == "Caro-Kann Defense: Panov Attack"
    assert names[8] == "Caro-Kann Defense: Panov Attack"  # 4…Nf6 unknown : the name before


def test_it_is_public(client: TestClient) -> None:
    assert client.post("/api/openings", json={"fens": [chess.STARTING_FEN]}).status_code == 200


@pytest.mark.parametrize(
    "body",
    [
        {"fens": []},
        {"fens": ["pas une fen"]},
        {"fens": ["8/8/8/8/8/8/8/8 w - - 0 1" + " " * 120]},
        {"fens": [chess.STARTING_FEN] * 402},
        {"fens": [chess.STARTING_FEN], "game": "x"},
    ],
    ids=["vide", "illisible", "trop-longue", "trop-de-positions", "champ-inconnu"],
)
def test_a_bad_body_is_a_422(client: TestClient, body: dict) -> None:
    assert client.post("/api/openings", json=body).status_code == 422


def test_along_carries_the_last_name_and_refuses_a_bad_fen() -> None:
    assert openings.along([chess.STARTING_FEN]) == [None]
    with pytest.raises(ValueError):
        openings.along(["nope"])
