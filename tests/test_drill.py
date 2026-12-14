"""Training on a passage of a game (#376, step 3) : the server plays the other
side's moves of the game, the player has to find theirs."""

from __future__ import annotations

from pathlib import Path

import pytest

from palamede_chessboard import drill, imports
from palamede_chessboard.chessboard_state import GameState
from tests.test_imports import LICHESS_PGN, RAW_PGN

# LICHESS_PGN : 1. e4 e5 2. Bc4 Nc6 3. Qh5 Nf6 4. Qxf7# 1-0 (7 plies)
# RAW_PGN : 1. f3 e5 2. g4 Qh4# 0-1 (4 plies)


def _game(tmp_path: Path, pgn: str) -> GameState:
    summary, _ = imports.store(tmp_path, "stephane", pgn)
    return imports.load(tmp_path, "stephane", summary.game_id)


@pytest.fixture
def scholar(tmp_path: Path) -> GameState:
    return _game(tmp_path, LICHESS_PGN)


def test_white_starts_on_their_own_move(scholar: GameState) -> None:
    assert drill.step(scholar, "white", 0, 7, 0) == {
        "correct": None,
        "expected": None,
        "reply": None,
        "ply": 0,
        "done": False,
    }


def test_black_starts_with_the_opponent_s_first_move(scholar: GameState) -> None:
    got = drill.step(scholar, "black", 0, 7, 0)
    assert got["reply"] == {"ply": 0, "san": "e4", "uci": "e2e4"}
    assert got["ply"] == 1 and got["done"] is False


def test_the_right_move_brings_the_reply(scholar: GameState) -> None:
    got = drill.step(scholar, "white", 0, 7, 0, "e2e4")
    assert got["correct"] is True
    assert got["expected"] == {"ply": 0, "san": "e4", "uci": "e2e4"}
    assert got["reply"] == {"ply": 1, "san": "e5", "uci": "e7e5"}
    assert got["ply"] == 2 and got["done"] is False


def test_a_wrong_move_tells_the_expected_one_and_stays(scholar: GameState) -> None:
    got = drill.step(scholar, "white", 0, 7, 2, "g1f3")
    assert got == {
        "correct": False,
        "expected": {"ply": 2, "san": "Bc4", "uci": "f1c4"},
        "reply": None,
        "ply": 2,
        "done": False,
    }


def test_the_last_move_of_the_game_ends_the_passage(scholar: GameState) -> None:
    got = drill.step(scholar, "white", 0, 7, 6, "h5f7")
    assert got["correct"] is True and got["reply"] is None
    assert got["ply"] == 7 and got["done"] is True


def test_the_passage_ends_where_asked_without_the_reply_past_it(scholar: GameState) -> None:
    # [0, 3) : e4 e5 Bc4 ; the reply Nc6 (ply 3) is out of the passage.
    got = drill.step(scholar, "white", 0, 3, 2, "f1c4")
    assert got["reply"] is None and got["ply"] == 3 and got["done"] is True


def test_a_passage_ending_on_the_opponent_s_move_plays_it(scholar: GameState) -> None:
    got = drill.step(scholar, "white", 0, 4, 2, "f1c4")
    assert got["reply"]["san"] == "Nc6" and got["ply"] == 4 and got["done"] is True


def test_a_passage_in_the_middle(scholar: GameState) -> None:
    # Black from ply 2 : White's Bc4 first, then Nc6 is Black's to find.
    start = drill.step(scholar, "black", 2, 6, 2)
    assert start["reply"]["san"] == "Bc4" and start["ply"] == 3
    got = drill.step(scholar, "black", 2, 6, 3, "b8c6")
    assert got["reply"]["san"] == "Qh5" and got["ply"] == 5


def test_only_the_squares_count_for_a_promotion(scholar: GameState) -> None:
    # The viewer sends a queen ; the squares decide (documented in the module).
    got = drill.step(scholar, "white", 0, 7, 0, "e2e4q")
    assert got["correct"] is True


def test_the_other_side_too(tmp_path: Path) -> None:
    game = _game(tmp_path, RAW_PGN)
    start = drill.step(game, "black", 0, 4, 0)
    assert start["reply"]["san"] == "f3" and start["ply"] == 1
    got = drill.step(game, "black", 0, 4, 3, "d8h4")
    assert got["correct"] is True and got["done"] is True


@pytest.mark.parametrize(
    ("args", "words"),
    [
        (("red", 0, 7, 0, None), "Camp inconnu"),
        (("white", 3, 3, 3, None), "Passage invalide"),
        (("white", 5, 2, 5, None), "Passage invalide"),
        (("white", -1, 7, -1, None), "Passage invalide"),
        (("white", 0, 8, 0, None), "Passage invalide"),
        (("white", 1, 2, 1, None), "Aucun coup de ce camp"),
        (("white", 0, 7, 2, None), "seul le début"),
        (("white", 0, 7, 1, "e7e5"), "pas à vous"),
        (("white", 0, 3, 4, "d1h5"), "hors du passage"),
        (("white", 2, 7, 0, "e2e4"), "hors du passage"),
        (("white", 0, 7, 0, "zz"), "Coup illisible"),
    ],
    ids=[
        "camp",
        "vide",
        "a-l-envers",
        "negatif",
        "au-dela",
        "aucun-coup",
        "debut-sans-coup",
        "pas-son-tour",
        "apres-la-fin",
        "avant-le-debut",
        "uci",
    ],
)
def test_refusals(scholar: GameState, args: tuple, words: str) -> None:
    with pytest.raises(drill.DrillRefused, match=words):
        drill.step(scholar, *args)
