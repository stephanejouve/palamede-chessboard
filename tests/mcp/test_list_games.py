"""Tests for `palamede_chessboard.mcp_chessboard_server` — chess_list_games tool (#267).

Carved out of the pre-split 1471l test_mcp_chessboard_server.py.
Shared `games_dir` fixture lives in tests/mcp/conftest.py.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from palamede_chessboard.chessboard_state import GameMetadata, GameState
from palamede_chessboard.chessboard_viewer import build_app
from palamede_chessboard.mcp_chessboard_server import call_tool
from tests.mcp.conftest import _decode


def _seed_game(
    games_dir: Path,
    game_id: str,
    *,
    white: str = "leader",
    black: str = "junior",
    result: str = "*",
    rated: bool = True,
) -> GameState:
    state = GameState.create(
        GameMetadata(game_id=game_id, white=white, black=black, rated=rated),
        games_dir=games_dir,
    )
    if result != "*":
        state.metadata.result = result
        state.save()
    return state


class TestListGamesTool:
    @pytest.mark.asyncio
    async def test_empty_dir(self, games_dir: Path) -> None:
        # Remove the arbiter pidfile side-effect — no game created.
        body = _decode(await call_tool("chess_list_games", {}))
        assert body == {
            "status": "ok",
            "in_progress": [],
            "completed": [],
            "completed_total": 0,
            "has_more": False,
        }

    @pytest.mark.asyncio
    async def test_returns_summaries(self, games_dir: Path) -> None:
        await call_tool(
            "chess_create_game",
            {"game_id": "g1", "white": "junior", "black": "leader"},
        )
        await call_tool(
            "chess_create_game",
            {"game_id": "g2", "white": "admin", "black": "leader"},
        )
        body = _decode(await call_tool("chess_list_games", {}))
        assert body["status"] == "ok"
        assert body["completed"] == []
        assert body["completed_total"] == 0
        assert body["has_more"] is False
        ids = {g["game_id"] for g in body["in_progress"]}
        assert ids == {"g1", "g2"}
        for g in body["in_progress"]:
            assert set(g.keys()) == {
                "game_id",
                "white",
                "black",
                "result",
                "ply",
                "turn",
                "is_game_over",
                "mtime",
                "rated",  # #46 : viewer selector badge
                "date",
            }
            assert g["turn"] == "white"

    @pytest.mark.asyncio
    @pytest.mark.parametrize("who", ["leader", "Leader", "devleader"])
    async def test_player_filter_normalises_identity(self, games_dir: Path, who: str) -> None:
        await call_tool(
            "chess_create_game",
            {"game_id": "jl", "white": "junior", "black": "Leader"},
        )
        await call_tool(
            "chess_create_game",
            {"game_id": "ac", "white": "admin", "black": "cd"},
        )
        body = _decode(await call_tool("chess_list_games", {"player": who}))
        assert [g["game_id"] for g in body["in_progress"]] == ["jl"]
        assert body["completed"] == []

    @pytest.mark.asyncio
    async def test_active_only(self, games_dir: Path) -> None:
        await call_tool(
            "chess_create_game",
            {"game_id": "live", "white": "a", "black": "b"},
        )
        await call_tool(
            "chess_create_game",
            {"game_id": "done", "white": "a", "black": "b"},
        )
        await call_tool("chess_resign", {"game_id": "done", "by": "white"})
        body = _decode(await call_tool("chess_list_games", {"active_only": True}))
        assert [g["game_id"] for g in body["in_progress"]] == ["live"]
        assert body["completed"] == []
        assert body["completed_total"] == 0
        assert body["has_more"] is False

    @pytest.mark.asyncio
    async def test_active_only_combined_with_q_and_player(self, games_dir: Path) -> None:
        _seed_game(games_dir, "live-alpha", white="leader", black="junior", result="*")
        _seed_game(games_dir, "live-beta", white="admin", black="cd", result="*")
        _seed_game(games_dir, "done-alpha", white="leader", black="junior", result="1-0")
        body = _decode(
            await call_tool(
                "chess_list_games",
                {"active_only": True, "q": "ALPHA", "player": "devleader"},
            )
        )
        assert [g["game_id"] for g in body["in_progress"]] == ["live-alpha"]
        assert body["completed"] == []
        assert body["completed_total"] == 0

    @pytest.mark.asyncio
    async def test_text_search_q(self, games_dir: Path) -> None:
        _seed_game(games_dir, "exo-001", white="alice", black="bob", result="1-0", rated=False)
        _seed_game(games_dir, "match-a", white="Admin", black="junior", result="0-1")
        _seed_game(games_dir, "match-b", white="leader", black="cd", result="*")

        by_id = _decode(await call_tool("chess_list_games", {"q": "EXO"}))
        assert [g["game_id"] for g in by_id["completed"]] == ["exo-001"]
        assert by_id["in_progress"] == []

        by_player = _decode(await call_tool("chess_list_games", {"q": "admin"}))
        assert [g["game_id"] for g in by_player["completed"]] == ["match-a"]

    @pytest.mark.asyncio
    async def test_exercises_false_hides_finished_unrated_only(self, games_dir: Path) -> None:
        _seed_game(games_dir, "exo-done", result="1-0", rated=False)
        _seed_game(games_dir, "rated-done", result="0-1", rated=True)
        _seed_game(games_dir, "exo-live", result="*", rated=False)

        body = _decode(await call_tool("chess_list_games", {"exercises": False}))
        assert [g["game_id"] for g in body["in_progress"]] == ["exo-live"]
        assert [g["game_id"] for g in body["completed"]] == ["rated-done"]
        assert body["completed_total"] == 1
        assert body["has_more"] is False

    @pytest.mark.asyncio
    async def test_pagination_completed_and_unpaged_in_progress(self, games_dir: Path) -> None:
        for i in range(25):
            _seed_game(games_dir, f"done-{i:02}", result="1-0")
        for i in range(3):
            _seed_game(games_dir, f"live-{i:02}", result="*")

        first = _decode(await call_tool("chess_list_games", {}))
        assert len(first["in_progress"]) == 3
        assert len(first["completed"]) == 20
        assert first["completed_total"] == 25
        assert first["has_more"] is True

        second = _decode(await call_tool("chess_list_games", {"limit": 20, "offset": 20}))
        assert len(second["in_progress"]) == 3
        assert len(second["completed"]) == 5
        assert second["completed_total"] == 25
        assert second["has_more"] is False

        zero = _decode(await call_tool("chess_list_games", {"limit": 0}))
        assert len(zero["in_progress"]) == 3
        assert zero["completed"] == []
        assert zero["completed_total"] == 25
        assert zero["has_more"] is True

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "bad_args",
        [
            {"limit": -1},
            {"limit": 101},
            {"limit": True},
            {"limit": "10"},
            {"offset": -1},
            {"offset": False},
            {"q": "x" * 65},
            {"q": 123},
            {"player": "y" * 65},
            {"player": 123},
            {"exercises": "false"},
            {"active_only": "true"},
        ],
    )
    async def test_rejects_invalid_arguments(self, games_dir: Path, bad_args: dict) -> None:
        body = _decode(await call_tool("chess_list_games", bad_args))
        assert body["status"] == "error"
        assert body["code"] == "CHESSBOARD_ERROR"

    @pytest.mark.asyncio
    async def test_parity_with_http_api_games(self, games_dir: Path) -> None:
        _seed_game(games_dir, "live-1", white="Leader", black="junior", result="*")
        _seed_game(games_dir, "exo-live", white="Leader", black="maia", result="*", rated=False)
        _seed_game(games_dir, "exo-done", white="Leader", black="maia", result="1-0", rated=False)
        _seed_game(games_dir, "rated-1", white="Leader", black="admin", result="1-0", rated=True)
        _seed_game(games_dir, "rated-2", white="admin", black="Leader", result="0-1", rated=True)
        _seed_game(games_dir, "other", white="admin", black="cd", result="1/2-1/2", rated=True)

        client = TestClient(build_app())
        cases = [
            ({}, ""),
            ({"player": "devleader"}, "player=devleader"),
            ({"q": "exo"}, "q=exo"),
            ({"exercises": False, "limit": 1, "offset": 0}, "exercises=false&limit=1&offset=0"),
            ({"exercises": False, "limit": 1, "offset": 1}, "exercises=false&limit=1&offset=1"),
        ]
        for mcp_args, query in cases:
            http_resp = client.get(f"/api/games?{query}" if query else "/api/games")
            assert http_resp.status_code == 200
            mcp_body = _decode(await call_tool("chess_list_games", mcp_args))
            assert mcp_body.pop("status") == "ok"
            assert mcp_body == http_resp.json()
