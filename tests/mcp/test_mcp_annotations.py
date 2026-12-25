"""The MCP tools of the coach's board shapes (#395, PR 2)."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from palamede_chessboard._mcp_tool_handlers import TOOL_HANDLERS
from palamede_chessboard.chessboard_state import GameMetadata, GameState, TimeControl
from palamede_chessboard.players.observe import RULES

ARROW = {"orig": "g1", "dest": "f3", "brush": "green"}


@pytest.fixture
def games_dir(tmp_path: Path) -> Path:
    GameState.create(
        GameMetadata(
            game_id="g1", white="w", black="b", time_control=TimeControl(format="unrated")
        ),
        games_dir=tmp_path,
    ).play_move("e4")
    return tmp_path


def _call(tool: str, arguments: dict, games_dir: Path) -> dict:
    return asyncio.run(TOOL_HANDLERS[tool](arguments, games_dir))


def test_set_get_clear(games_dir: Path) -> None:
    got = _call(
        "chess_set_board_annotations", {"game_id": "g1", "ply": 1, "shapes": [ARROW]}, games_dir
    )
    assert got == {"status": "ok", "annotations": {"1": [ARROW]}}
    assert _call("chess_get_board_annotations", {"game_id": "g1"}, games_dir)["annotations"] == {
        "1": [ARROW]
    }
    assert _call("chess_clear_board_annotations", {"game_id": "g1"}, games_dir) == {
        "status": "ok",
        "annotations": {},
    }


def test_writing_is_a_commenter_s_right() -> None:
    assert RULES["chess_set_board_annotations"] == RULES["chess_post_commentary"]
    assert RULES["chess_clear_board_annotations"] == RULES["chess_post_commentary"]
    assert "chess_get_board_annotations" not in RULES  # a read : any authenticated caller
