"""The shapes a coach draws on the board, outside the PGN (#395, PR 2)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from palamede_chessboard import board_annotations
from palamede_chessboard.chessboard_state import GameMetadata, GameState, TimeControl
from palamede_chessboard.errors import AnnotationRefusedError, GameNotFoundError

ARROW = {"orig": "g1", "dest": "f3", "brush": "green"}
SQUARE = {"orig": "e4", "brush": "red"}


@pytest.fixture
def game(tmp_path: Path) -> Path:
    state = GameState.create(
        GameMetadata(
            game_id="g1", white="w", black="b", time_control=TimeControl(format="unrated")
        ),
        games_dir=tmp_path,
    )
    state.play_move("e4")
    state.play_move("e5")
    return tmp_path


def test_shapes_are_drawn_per_ply_and_replaced(game: Path) -> None:
    board_annotations.set_annotations("g1", ply=1, shapes=[ARROW, SQUARE], games_dir=game)
    board_annotations.set_annotations("g1", ply=2, shapes=[SQUARE], games_dir=game)
    assert board_annotations.get_annotations("g1", games_dir=game) == {
        1: [ARROW, SQUARE],
        2: [SQUARE],
    }
    again = board_annotations.set_annotations("g1", ply=1, shapes=[SQUARE], games_dir=game)
    assert again == {1: [SQUARE], 2: [SQUARE]}  # the ply's shapes are replaced, not added


def test_an_empty_set_removes_the_ply_and_clear_erases(game: Path) -> None:
    board_annotations.set_annotations("g1", ply=0, shapes=[ARROW], games_dir=game)
    board_annotations.set_annotations("g1", ply=2, shapes=[ARROW], games_dir=game)
    assert board_annotations.set_annotations("g1", ply=0, shapes=[], games_dir=game) == {2: [ARROW]}
    board_annotations.set_annotations("g1", ply=1, shapes=[SQUARE], games_dir=game)
    assert board_annotations.clear_annotations("g1", ply=1, games_dir=game) == {2: [ARROW]}
    assert board_annotations.clear_annotations("g1", games_dir=game) == {}
    assert board_annotations.get_annotations("g1", games_dir=game) == {}


def test_the_pgn_is_never_touched(game: Path) -> None:
    before = (game / "g1.pgn").read_text()
    board_annotations.set_annotations("g1", ply=2, shapes=[ARROW], games_dir=game)
    assert (game / "g1.pgn").read_text() == before
    side_car = json.loads((game / "annotations" / "g1.json").read_text())
    assert side_car == {"2": [ARROW]}


def test_an_arrow_onto_its_own_square_is_a_square(game: Path) -> None:
    got = board_annotations.set_annotations(
        "g1", ply=1, shapes=[{"orig": "d4", "dest": "d4", "brush": "blue"}], games_dir=game
    )
    assert got == {1: [{"orig": "d4", "brush": "blue"}]}


@pytest.mark.parametrize(
    ("ply", "shapes", "said"),
    [
        (1, [{"orig": "i9", "brush": "green"}], "orig must be a square"),
        (1, [{"orig": "e4", "dest": "e9", "brush": "green"}], "dest must be a square"),
        (1, [{"orig": "e4", "brush": "purple"}], "brush must be one of"),
        (1, [{"orig": "e4", "brush": "green", "label": "x"}], "orig, dest\\?, brush"),
        (1, [SQUARE] * (board_annotations.MAX_SHAPES + 1), "at most"),
        (1, "e4", "must be a list"),
        (3, [SQUARE], "ply must be between 0 and 2"),
        (-1, [SQUARE], "ply must be between 0 and 2"),
        (True, [SQUARE], "ply must be between 0 and 2"),
    ],
    ids=[
        "case",
        "fleche",
        "pinceau",
        "cle",
        "trop",
        "liste",
        "ply-au-dela",
        "ply-negatif",
        "ply-bool",
    ],
)
def test_out_of_bounds_is_refused_and_nothing_written(
    game: Path, ply: object, shapes: object, said: str
) -> None:
    with pytest.raises(AnnotationRefusedError, match=said):
        board_annotations.set_annotations("g1", ply=ply, shapes=shapes, games_dir=game)  # type: ignore[arg-type]
    assert not (game / "annotations").exists()


def test_an_unknown_game_is_refused_and_creates_nothing(tmp_path: Path) -> None:
    with pytest.raises(GameNotFoundError):
        board_annotations.set_annotations("nope", ply=0, shapes=[SQUARE], games_dir=tmp_path)
    with pytest.raises(GameNotFoundError):
        board_annotations.clear_annotations("nope", games_dir=tmp_path)
    assert not (tmp_path / "annotations").exists()
    assert board_annotations.get_annotations("nope", games_dir=tmp_path) == {}
