"""Strict mode of MCP player authentication (#34 step 3, #268, decision m5r2)."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from palamede_chessboard import mcp_chessboard_server as srv
from palamede_chessboard import refusals
from palamede_chessboard.chessboard_clock import init_and_save_clock
from palamede_chessboard.chessboard_state import GameMetadata, GameState, TimeControl
from palamede_chessboard.mcp_chessboard_server import call_tool
from palamede_chessboard.players import observe as obs
from palamede_chessboard.players import registry
from palamede_chessboard.players import tokens as token_format
from tests.mcp.conftest import _decode

HTTP_HEADERS = {
    "Accept": "application/json, text/event-stream",
    "Content-Type": "application/json",
}


@pytest.fixture
def strict_env(games_dir: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    monkeypatch.delenv(registry.REGISTRY_ENV, raising=False)
    monkeypatch.setenv(obs.AUTH_MODE_ENV, "strict")
    issued: dict[str, str] = {}
    for pid in ("leader", "junior", "admin", "cd", "maia"):
        registry.add_player(games_dir, pid, kind="agent")
        issued[pid] = registry.issue_token(games_dir, pid, label="strict-tests")
    GameState.create(
        GameMetadata(
            game_id="g", white="Leader", black="junior", arbiter="admin", spectators=["cd"]
        ),
        games_dir=games_dir,
    )
    return issued


@pytest.fixture
def as_caller(monkeypatch: pytest.MonkeyPatch):
    """Set the MCP caller headers: Bearer token, empty HTTP headers, or ``None`` (stdio)."""

    def use(token: str | None, *, stdio: bool = False) -> None:
        if stdio:
            monkeypatch.setattr(srv, "_request_headers", lambda: None)
            return
        headers = {"authorization": f"Bearer {token}"} if token else {}
        monkeypatch.setattr(srv, "_request_headers", lambda h=headers: h)

    return use


async def _call(name: str, arguments: dict | None = None) -> dict:
    return _decode(await call_tool(name, arguments or {}))


# ---- decision (a) : token required everywhere, even stdio ; chess_whoami exempt ----


@pytest.mark.parametrize(
    ("tool", "args"),
    [
        ("chess_view_state", {"game_id": "g"}),
        ("chess_list_games", {}),
        ("chess_play_move", {"game_id": "g", "move_san": "e4"}),
        ("chess_resign", {"game_id": "g", "by": "white"}),
        ("chess_create_game", {"game_id": "new-g", "white": "leader", "black": "junior"}),
        ("chess_create_lesson", {"theme": "italienne", "white": "leader", "black": "junior"}),
    ],
)
@pytest.mark.parametrize("stdio", [False, True], ids=["http", "stdio"])
async def test_strict_refuses_unauthenticated_calls(
    strict_env: dict[str, str],
    as_caller,
    games_dir: Path,
    tool: str,
    args: dict,
    stdio: bool,
) -> None:
    as_caller(None, stdio=stdio)
    answer = await _call(tool, args)
    assert answer["status"] == "error"
    assert answer["code"] == "UNAUTHENTICATED"
    assert answer["reason"] == refusals.refusal_text("UNAUTHENTICATED")
    assert GameState.load("g", games_dir=games_dir).san_history == []
    assert not (games_dir / "new-g.pgn").exists()


async def test_strict_refuses_invalid_and_revoked_tokens(
    strict_env: dict[str, str], as_caller, games_dir: Path
) -> None:
    as_caller("plm_00000000_" + "a" * 43)
    answer = await _call("chess_view_state", {"game_id": "g"})
    assert (answer["status"], answer["code"]) == ("error", "UNAUTHENTICATED")

    token_id, _ = token_format.parse_token(strict_env["cd"])
    registry.revoke_token(games_dir, "cd", token_id)
    as_caller(strict_env["cd"])
    revoked = await _call("chess_view_state", {"game_id": "g"})
    assert (revoked["status"], revoked["code"]) == ("error", "UNAUTHENTICATED")


@pytest.mark.parametrize("stdio", [False, True], ids=["http", "stdio"])
async def test_whoami_remains_callable_without_token_in_strict(
    strict_env: dict[str, str], as_caller, stdio: bool
) -> None:
    as_caller(None, stdio=stdio)
    assert await _call("chess_whoami") == {
        "status": "ok",
        "authenticated": False,
        "player": None,
        "kind": None,
    }
    as_caller(strict_env["leader"])
    assert await _call("chess_whoami") == {
        "status": "ok",
        "authenticated": True,
        "player": "leader",
        "kind": "agent",
    }


async def test_strict_refuses_when_registry_is_unreadable(
    strict_env: dict[str, str], as_caller, games_dir: Path
) -> None:
    registry.registry_path(games_dir).write_text("{cassé", encoding="utf-8")
    as_caller(strict_env["leader"])
    answer = await _call("chess_view_state", {"game_id": "g"})
    assert (answer["status"], answer["code"]) == ("error", "REGISTRY_UNREADABLE")
    assert answer["reason"] == refusals.refusal_text("REGISTRY_UNREADABLE")


# ---- authorisation rules (#34 §2) ----


async def test_strict_play_move_enforces_turn_and_membership(
    strict_env: dict[str, str], as_caller, games_dir: Path
) -> None:
    as_caller(strict_env["junior"])
    wrong_turn = await _call("chess_play_move", {"game_id": "g", "move_san": "e4"})
    assert (wrong_turn["status"], wrong_turn["code"]) == ("error", "NOT_YOUR_TURN")
    assert wrong_turn["reason"] == refusals.refusal_text("NOT_YOUR_TURN")

    as_caller(strict_env["admin"])
    not_player = await _call("chess_play_move", {"game_id": "g", "move_san": "e4"})
    assert (not_player["status"], not_player["code"]) == ("error", "NOT_A_PLAYER")
    assert GameState.load("g", games_dir=games_dir).san_history == []

    as_caller(strict_env["leader"])
    ok = await _call("chess_play_move", {"game_id": "g", "move_san": "e4"})
    assert ok["status"] == "ok"
    assert GameState.load("g", games_dir=games_dir).san_history == ["e4"]


@pytest.mark.parametrize(
    "tool", ["chess_resign", "chess_offer_draw", "chess_agree_draw", "chess_decline_draw"]
)
async def test_strict_end_actions_refuse_non_players(
    strict_env: dict[str, str], as_caller, games_dir: Path, tool: str
) -> None:
    as_caller(strict_env["cd"])
    answer = await _call(tool, {"game_id": "g", "by": "cd"})
    assert (answer["status"], answer["code"]) == ("error", "NOT_A_PLAYER")
    assert GameState.load("g", games_dir=games_dir).metadata.result == "*"


async def test_strict_create_game_and_lesson_require_creator_role(
    strict_env: dict[str, str], as_caller, games_dir: Path
) -> None:
    as_caller(strict_env["maia"])
    refused_game = await _call(
        "chess_create_game",
        {"game_id": "g2", "white": "leader", "black": "junior", "arbiter": "admin"},
    )
    assert (refused_game["status"], refused_game["code"]) == ("error", "NOT_A_PLAYER")
    assert not (games_dir / "g2.pgn").exists()

    refused_lesson = await _call(
        "chess_create_lesson",
        {"theme": "italienne", "white": "leader", "black": "junior", "arbiter": "admin"},
    )
    assert (refused_lesson["status"], refused_lesson["code"]) == ("error", "NOT_A_PLAYER")

    as_caller(strict_env["leader"])
    ok_lesson = await _call(
        "chess_create_lesson",
        {"theme": "italienne", "white": "leader", "black": "junior", "arbiter": "admin"},
    )
    assert ok_lesson["status"] == "ok"


async def test_strict_commentary_and_annotations_require_commenter(
    strict_env: dict[str, str], as_caller
) -> None:
    as_caller(strict_env["maia"])
    refused_c = await _call(
        "chess_post_commentary", {"game_id": "g", "ply": 0, "source": "maia", "text": "test"}
    )
    assert (refused_c["status"], refused_c["code"]) == ("error", "NOT_ALLOWED")

    refused_a = await _call(
        "chess_set_board_annotations",
        {"game_id": "g", "ply": 0, "shapes": [{"orig": "e2", "dest": "e4", "brush": "green"}]},
    )
    assert (refused_a["status"], refused_a["code"]) == ("error", "NOT_ALLOWED")

    as_caller(strict_env["cd"])  # declared spectator
    ok_c = await _call(
        "chess_post_commentary", {"game_id": "g", "ply": 0, "source": "cd", "text": "ok"}
    )
    assert ok_c["status"] == "ok"


async def test_strict_clock_start_allows_arbiter_and_refuses_spectator(
    strict_env: dict[str, str], as_caller, games_dir: Path
) -> None:
    init_and_save_clock("g", TimeControl(format="rapid", start_seconds=600), games_dir=games_dir)
    as_caller(strict_env["cd"])
    refused = await _call("chess_clock_start", {"game_id": "g"})
    assert (refused["status"], refused["code"]) == ("error", "NOT_A_PLAYER")

    as_caller(strict_env["admin"])
    ok = await _call("chess_clock_start", {"game_id": "g"})
    assert ok["status"] == "ok"


async def test_strict_preferences_require_own_account(
    strict_env: dict[str, str], as_caller
) -> None:
    as_caller(strict_env["leader"])
    refused = await _call("chess_set_player_preferences", {"player": "junior", "max_concurrent": 2})
    assert (refused["status"], refused["code"]) == ("error", "NOT_YOUR_ACCOUNT")

    ok = await _call("chess_set_player_preferences", {"player": "Leader", "max_concurrent": 2})
    assert ok["status"] == "ok"


# ---- decision (b) : mismatched `by` is refused ----


async def test_strict_refuses_mismatched_by_and_allows_matching_by(
    strict_env: dict[str, str], as_caller, games_dir: Path
) -> None:
    as_caller(strict_env["leader"])
    bad_move = await _call("chess_play_move", {"game_id": "g", "move_san": "e4", "by": "junior"})
    assert (bad_move["status"], bad_move["code"]) == ("error", "BY_MISMATCH")
    assert GameState.load("g", games_dir=games_dir).san_history == []

    # White cannot resign or offer a draw on Black's behalf.
    bad_resign = await _call("chess_resign", {"game_id": "g", "by": "black"})
    assert (bad_resign["status"], bad_resign["code"]) == ("error", "BY_MISMATCH")
    bad_draw = await _call("chess_offer_draw", {"game_id": "g", "by": "junior"})
    assert (bad_draw["status"], bad_draw["code"]) == ("error", "BY_MISMATCH")
    assert GameState.load("g", games_dir=games_dir).metadata.result == "*"

    # Matching by (case-insensitive or own side) succeeds.
    ok_move = await _call("chess_play_move", {"game_id": "g", "move_san": "e4", "by": "Leader"})
    assert ok_move["status"] == "ok"

    as_caller(strict_env["junior"])
    ok_reply = await _call("chess_play_move", {"game_id": "g", "move_san": "e5", "by": "black"})
    assert ok_reply["status"] == "ok"
    assert GameState.load("g", games_dir=games_dir).san_history == ["e4", "e5"]


async def test_strict_relay_team_by_matching_and_spoofing(
    strict_env: dict[str, str], as_caller, games_dir: Path
) -> None:
    GameState.create(
        GameMetadata(
            game_id="relais",
            white="relais-equipe",
            black="maia",
            white_team=["leader", "junior"],
            arbiter="admin",
        ),
        games_dir=games_dir,
    )
    as_caller(strict_env["junior"])
    spoof = await _call("chess_play_move", {"game_id": "relais", "move_san": "e4", "by": "leader"})
    assert (spoof["status"], spoof["code"]) == ("error", "BY_MISMATCH")

    ok = await _call("chess_play_move", {"game_id": "relais", "move_san": "e4", "by": "white"})
    assert ok["status"] == "ok"


async def test_strict_unknown_game_with_side_by_returns_game_not_found(
    strict_env: dict[str, str], as_caller
) -> None:
    as_caller(strict_env["leader"])
    answer = await _call("chess_play_move", {"game_id": "absente", "move_san": "e4", "by": "white"})
    assert (answer["status"], answer["code"]) == ("error", "GAME_NOT_FOUND")


# ---- decision (c) : exercise games stay viewer-only even with a valid token ----


async def test_strict_exercise_game_stays_viewer_only(
    strict_env: dict[str, str], as_caller
) -> None:
    as_caller(strict_env["leader"])
    answer = await _call("chess_play_move", {"game_id": "exo.tactique-1", "move_san": "e4"})
    assert (answer["status"], answer["code"]) == ("error", "EXERCISE_VIEWER_ONLY")


# ---- end-to-end HTTP transport & token secrecy ----


def _http_call(client: TestClient, name: str, arguments: dict, token: str | None) -> dict:
    headers = dict(HTTP_HEADERS)
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments},
    }
    resp = client.post("/mcp/", headers=headers, json=body)
    assert resp.status_code == 200
    text = resp.text
    data = (
        resp.json()
        if text.lstrip().startswith("{")
        else json.loads(next(line[5:] for line in text.splitlines() if line.startswith("data:")))
    )
    return json.loads(data["result"]["content"][0]["text"])


def test_http_end_to_end_strict_refuses_and_never_logs_token(
    strict_env: dict[str, str], games_dir: Path, caplog: pytest.LogCaptureFixture
) -> None:
    junior = strict_env["junior"]
    leader = strict_env["leader"]
    with caplog.at_level(logging.WARNING), TestClient(srv.build_http_app()) as client:
        # Anonymous whoami works; anonymous read is refused.
        who = _http_call(client, "chess_whoami", {}, None)
        assert who["status"] == "ok" and who["authenticated"] is False

        anon_read = _http_call(client, "chess_view_state", {"game_id": "g"}, None)
        assert (anon_read["status"], anon_read["code"]) == ("error", "UNAUTHENTICATED")

        # Out-of-turn move refused; nothing written.
        bad = _http_call(client, "chess_play_move", {"game_id": "g", "move_san": "e4"}, junior)
        assert (bad["status"], bad["code"]) == ("error", "NOT_YOUR_TURN")

        # Valid turn & matching by succeeds.
        ok = _http_call(
            client, "chess_play_move", {"game_id": "g", "move_san": "e4", "by": "white"}, leader
        )
        assert ok["status"] == "ok"

    assert GameState.load("g", games_dir=games_dir).san_history == ["e4"]
    secret_part = junior.split("_", 2)[2]
    assert secret_part not in caplog.text
