"""Arrows and coloured squares of a PGN, for chessground (#395)."""

from __future__ import annotations

import io

import chess.pgn

from palamede_chessboard import shapes

PGN = """[Event "Etude"]

{ [%csl Ge4,Rd5] } 1. e4 { [%cal Gg1f3,Bf1c4,Yd2d4,Re2e4] Quatre couleurs. } 1... c6
( 1... e5 { [%cal Rg1f3] variante } ) 2. d4 { sans balise } d5 *
"""


def _game() -> chess.pgn.Game:
    game = chess.pgn.read_game(io.StringIO(PGN))
    assert game is not None
    return game


def test_an_arrow_and_a_square_in_chessground_s_shape() -> None:
    first = _game().next()
    assert first is not None
    assert shapes.shapes_of(first) == [
        {"orig": "g1", "dest": "f3", "brush": "green"},
        {"orig": "f1", "dest": "c4", "brush": "blue"},
        {"orig": "d2", "dest": "d4", "brush": "yellow"},
        {"orig": "e2", "dest": "e4", "brush": "red"},
    ]
    # A square : its tail is its head, it has no « dest ».
    assert shapes.shapes_of(_game()) == [
        {"orig": "e4", "brush": "green"},
        {"orig": "d5", "brush": "red"},
    ]


def test_one_list_per_position_of_the_main_line() -> None:
    per_ply = shapes.mainline_shapes(PGN)
    assert len(per_ply) == 5  # the start and 4 plies
    assert per_ply[0] == [{"orig": "e4", "brush": "green"}, {"orig": "d5", "brush": "red"}]
    assert len(per_ply[1]) == 4  # after 1.e4
    assert per_ply[2] == []  # 1...c6 : the variation 1...e5 draws elsewhere
    assert per_ply[3] == [] and per_ply[4] == []  # a comment without tags draws nothing


def test_nothing_to_draw() -> None:
    assert shapes.mainline_shapes("1. e4 e5 *") == [[], [], []]
    assert shapes.mainline_shapes("") == []


def test_positions_get_their_shapes_and_nothing_past_the_known_ones() -> None:
    positions = [{"fen": "a"}, {"fen": "b"}, {"fen": "c"}]
    got = shapes.with_shapes(positions, [[{"orig": "e4", "brush": "green"}], []])
    assert got == [
        {"fen": "a", "shapes": [{"orig": "e4", "brush": "green"}]},
        {"fen": "b", "shapes": []},
        {"fen": "c", "shapes": []},
    ]
    assert positions[0] == {"fen": "a"}  # the input is not changed
