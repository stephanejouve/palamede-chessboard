"""Pawn structures and their plans (#407, PR 2) : deterministic, from the pawns."""

from __future__ import annotations

import chess
import pytest

from palamede_chessboard import pawn_structures


def _after(*sans: str) -> str:
    board = chess.Board()
    for san in sans:
        board.push_san(san)
    return board.fen()


def _keys(fen: str) -> list[tuple[str, str]]:
    return [(s["key"], s["owner"]) for s in pawn_structures.structures(fen)]


def test_the_starting_position_has_none() -> None:
    assert pawn_structures.structures(chess.STARTING_FEN) == []


@pytest.mark.parametrize(
    ("moves", "expected"),
    [
        # Queen's Gambit exchange : White plays the minority attack.
        (("d4", "d5", "c4", "e6", "Nc3", "Nf6", "cxd5", "exd5"), [("carlsbad", "white")]),
        # Caro-Kann exchange : the mirror, for Black.
        (("e4", "c6", "d4", "d5", "exd5", "cxd5"), [("carlsbad", "black")]),
        # French advance.
        (("e4", "e6", "d4", "d5", "e5"), [("french_chain", "white")]),
        # Caro-Kann advance with …e6 : the same chain.
        (("e4", "c6", "d4", "d5", "e5", "Bf5", "Nf3", "e6"), [("french_chain", "white")]),
        # Caro-Kann, Tartakower : …exf6.
        (
            ("e4", "c6", "d4", "d5", "Nc3", "dxe4", "Nxe4", "Nf6", "Nxf6+", "exf6"),
            [("tartakower", "black")],
        ),
        # Stonewall.
        (("d4", "d5", "e3", "e6", "f4", "c5", "c3"), [("stonewall", "white")]),
        # Sicilian, Maroczy bind.
        (("e4", "c5", "Nf3", "Nc6", "d4", "cxd4", "Nxd4", "g6", "c4"), [("maroczy", "white")]),
    ],
    ids=[
        "carlsbad",
        "carlsbad-inversee",
        "francaise",
        "caro-avance",
        "tartakower",
        "stonewall",
        "maroczy",
    ],
)
def test_the_structures_of_known_openings(moves: tuple[str, ...], expected: list) -> None:
    assert _keys(_after(*moves)) == expected


def test_an_isolated_queen_pawn_for_each_side() -> None:
    # White : d4 alone in the centre (no c- nor e-pawn).
    white = "r1bq1rk1/pp2bppp/2n1pn2/8/3P4/2NB1N2/PP3PPP/R1BQ1RK1 w - - 0 10"
    iqp = pawn_structures.structures(white)
    assert [(s["key"], s["owner"]) for s in iqp] == [("iqp", "white")]
    assert iqp[0]["name"] == "Pion isolé en d4 (PDI)"
    # Black : the mirror, its square named from Black's side.
    black = chess.Board(white).mirror().fen()
    mirrored = pawn_structures.structures(black)
    assert [(s["key"], s["owner"]) for s in mirrored] == [("iqp", "black")]
    assert mirrored[0]["name"] == "Pion isolé en d5 (PDI)"


def test_hanging_pawns_are_not_an_isolated_pawn() -> None:
    fen = "r2q1rk1/pb2bppp/1pn1pn2/8/2PP4/2N2N2/P3BPPP/R1BQ1RK1 w - - 0 11"
    assert _keys(fen) == [("hanging_pawns", "white")]


def test_the_plans_are_given_for_both_sides_from_their_own_side() -> None:
    (carlsbad,) = pawn_structures.structures(_after("e4", "c6", "d4", "d5", "exd5", "cxd5"))
    assert carlsbad["owner"] == "black"
    # Black owns it : the minority attack is Black's, with Black's squares.
    assert carlsbad["plans"]["black"][0] == "Attaque de minorité : b7-b5-b4 contre le pion c3."
    assert carlsbad["plans"]["white"][0] == "Jeu à l'aile roi, cavalier vers e5."
    assert set(carlsbad["plans"]) == {"white", "black"}


def test_every_structure_names_its_plans_and_leaves_no_field() -> None:
    for structure in pawn_structures.STRUCTURES:
        texts = (structure.name, *structure.owner_plans, *structure.opponent_plans)
        assert structure.owner_plans and structure.opponent_plans
        for owner in (chess.WHITE, chess.BLACK):
            for text in texts:
                assert "{" not in pawn_structures._named(text, owner), text


def test_an_invalid_fen_is_refused() -> None:
    with pytest.raises(ValueError):
        pawn_structures.structures("pas une position")
