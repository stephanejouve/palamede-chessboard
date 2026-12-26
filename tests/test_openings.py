"""The name of an opening, by position, from Lichess's table (CC0)."""

from __future__ import annotations

import chess

from palamede_chessboard import openings

CARO_KANN = {"eco": "B10", "name": "Caro-Kann Defense"}
PANOV = {"eco": "B13", "name": "Caro-Kann Defense: Panov Attack"}
SLAV = {"eco": "D11", "name": "Slav Defense: Modern Line"}


def _board(sans: str) -> chess.Board:
    board = chess.Board()
    for san in sans.split():
        board.push_san(san)
    return board


def test_a_known_position_has_its_eco_code_and_name() -> None:
    assert openings.named(_board("e4 c6").epd()) == CARO_KANN


def test_the_start_and_an_unknown_position_have_none() -> None:
    assert openings.named(chess.Board().epd()) is None
    assert openings.named(_board("e4 c6 d4 d5 exd5 cxd5 c4 Nf6").epd()) is None


def test_a_line_keeps_the_last_name_met() -> None:
    board = _board("e4 c6 d4 d5 exd5 cxd5 c4 Nf6")  # 4...Nf6 : not in the table
    assert openings.of_board(board) == PANOV
    epds = [chess.Board().epd(), _board("e4 c6").epd(), board.epd()]
    assert openings.last_named(epds) == CARO_KANN


def test_a_line_that_never_meets_the_table_has_no_name() -> None:
    assert openings.of_board(chess.Board()) is None
    assert openings.last_named([]) is None


def test_a_transposition_gets_the_name_of_the_position_reached() -> None:
    assert openings.of_board(_board("d4 d5 c4 c6 Nf3 Nf6")) == SLAV
    assert openings.of_board(_board("Nf3 d5 c4 c6 d4 Nf6")) == SLAV


def test_of_board_replays_from_the_board_s_own_start() -> None:
    board = _board("e4 c6 d4 d5")
    board.push_san("exd5")
    assert openings.of_board(board)["name"] == "Caro-Kann Defense: Exchange Variation"
    assert board.fen() == _board("e4 c6 d4 d5 exd5").fen()  # not touched


def test_the_table_ships_in_the_package_with_its_source_and_licence() -> None:
    assert openings.TABLE.parent.parent == openings.Path(openings.__file__).parent
    head = openings.TABLE.read_text(encoding="utf-8").splitlines()[:3]
    assert "lichess-org/chess-openings" in head[0] and "CC0-1.0" in head[0]
    assert head[1].startswith("# commit ") and head[2] == "epd\teco\tname"


def test_every_line_of_the_table_is_a_legal_position_with_a_code_and_a_name() -> None:
    table = openings._table()
    assert len(table) > 3000
    for epd, (eco, name) in table.items():
        board, _ = chess.Board.from_epd(epd)
        assert board.is_valid() and board.epd() == epd
        assert len(eco) == 3 and eco[0] in "ABCDE" and eco[1:].isdigit() and name
