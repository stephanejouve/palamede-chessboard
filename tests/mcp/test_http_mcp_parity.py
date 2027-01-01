"""Behavioral HTTP <-> MCP parity tests for declared twins (#269, #328).

Runs the FastAPI viewer app and the MCP server against the same temporary
``games_dir`` and player registry, without Stockfish. Every authenticated
call carries the player's Bearer token on both media so the suite stays
compatible with strict MCP authentication (#268).
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

import chess
import pytest
from fastapi.testclient import TestClient

from palamede_chessboard import mcp_chessboard_server, repertoire
from palamede_chessboard._mcp_tool_handlers import _analysis as mcp_analysis
from palamede_chessboard.chessboard_clock import init_and_save_clock
from palamede_chessboard.chessboard_state import GameMetadata, GameState, TimeControl
from palamede_chessboard.mcp_chessboard_server import call_tool
from palamede_chessboard.players import registry
from palamede_chessboard.viewer import build_app
from palamede_chessboard.viewer.routers import realtime as viewer_realtime
from tests.mcp.conftest import _decode

ARROW = {"orig": "g1", "dest": "f3", "brush": "green"}
SQUARE = {"orig": "e4", "brush": "blue"}
REPERTOIRE_PGN = "1. e4 c6 2. d4 d5 3. e5 ( 3. f3? ) 3... Bf5 *"

McpCaller = Callable[[str, dict[str, Any], str | None], Awaitable[dict[str, Any]]]


def _auth(token: str | None) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"} if token else {}


@pytest.fixture
def tokens(games_dir: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    monkeypatch.delenv(registry.REGISTRY_ENV, raising=False)
    issued: dict[str, str] = {}
    for pid, kind in (
        ("alice", "human"),
        ("bob", "agent"),
        ("carol", "human"),
        ("arbiter", "agent"),
    ):
        registry.add_player(games_dir, pid, kind=kind)
        issued[pid] = registry.issue_token(games_dir, pid, label="parity-tests")
    return issued


@pytest.fixture
def client(games_dir: Path) -> TestClient:
    return TestClient(build_app())


@pytest.fixture
def call_mcp(monkeypatch: pytest.MonkeyPatch) -> McpCaller:
    async def _call(tool: str, arguments: dict[str, Any], token: str | None) -> dict[str, Any]:
        headers = {"authorization": f"Bearer {token}"} if token else {}
        monkeypatch.setattr(mcp_chessboard_server, "_request_headers", lambda: headers)
        return _decode(await call_tool(tool, arguments))

    return _call


def _make_game(
    games_dir: Path,
    game_id: str,
    *,
    moves: tuple[str, ...] = (),
    rated: bool = False,
    time_control: TimeControl | None = None,
    resign_by: str | None = None,
) -> GameState:
    tc = time_control or TimeControl(format="unrated")
    state = GameState.create(
        GameMetadata(
            game_id=game_id,
            white="alice",
            black="bob",
            arbiter="arbiter",
            time_control=tc,
            rated=rated,
        ),
        games_dir=games_dir,
    )
    init_and_save_clock(game_id, tc, games_dir=games_dir)
    for san in moves:
        state.play_move(san)
    if resign_by is not None:
        state.resign(by=resign_by)
    return state


async def test_whoami_parity(
    client: TestClient, tokens: dict[str, str], call_mcp: McpCaller
) -> None:
    """GET /api/me <-> chess_whoami : valid token matches {player, kind} ; anonymous/unknown refused in HTTP (401) and reported anonymous in MCP (#266)."""
    http_ok = client.get("/api/me", headers=_auth(tokens["alice"]))
    assert http_ok.status_code == 200
    mcp_ok = await call_mcp("chess_whoami", {}, tokens["alice"])
    assert mcp_ok == {"status": "ok", "authenticated": True, **http_ok.json()}

    for token in (None, "plm_unknown_parity_token"):
        http_anon = client.get("/api/me", headers=_auth(token))
        assert http_anon.status_code == 401
        mcp_anon = await call_mcp("chess_whoami", {}, token)
        assert mcp_anon == {
            "status": "ok",
            "authenticated": False,
            "player": None,
            "kind": None,
        }


async def test_seat_parity(
    games_dir: Path, client: TestClient, tokens: dict[str, str], call_mcp: McpCaller
) -> None:
    """GET /api/games/{game_id}/seat <-> chess_seat : player, outsider, unauthenticated, 404."""
    _make_game(games_dir, "parity-seat")

    http_ok = client.get("/api/games/parity-seat/seat", headers=_auth(tokens["alice"]))
    mcp_ok = await call_mcp("chess_seat", {"game_id": "parity-seat"}, tokens["alice"])
    assert http_ok.status_code == 200
    assert mcp_ok == {"status": "ok", **http_ok.json()}

    http_ok_black = client.get("/api/games/parity-seat/seat", headers=_auth(tokens["bob"]))
    mcp_ok_black = await call_mcp("chess_seat", {"game_id": "parity-seat"}, tokens["bob"])
    assert http_ok_black.status_code == 200
    assert mcp_ok_black == {"status": "ok", **http_ok_black.json()}
    assert http_ok_black.json() != http_ok.json()

    http_out = client.get("/api/games/parity-seat/seat", headers=_auth(tokens["carol"]))
    mcp_out = await call_mcp("chess_seat", {"game_id": "parity-seat"}, tokens["carol"])
    assert http_out.status_code == 403
    assert http_out.headers.get("x-refusal-code") == "NOT_A_PLAYER"
    assert mcp_out["code"] == "NOT_A_PLAYER"
    assert mcp_out["reason"] == http_out.json()["detail"]

    http_anon = client.get("/api/games/parity-seat/seat")
    mcp_anon = await call_mcp("chess_seat", {"game_id": "parity-seat"}, None)
    assert http_anon.status_code == 401
    assert http_anon.headers.get("x-refusal-code") == "UNAUTHENTICATED"
    assert mcp_anon["code"] == "UNAUTHENTICATED"
    assert mcp_anon["reason"] == http_anon.json()["detail"]

    http_missing = client.get("/api/games/does-not-exist/seat", headers=_auth(tokens["alice"]))
    mcp_missing = await call_mcp("chess_seat", {"game_id": "does-not-exist"}, tokens["alice"])
    assert http_missing.status_code == 404
    assert mcp_missing["code"] == "GAME_NOT_FOUND"


async def test_raw_pgn_parity(
    games_dir: Path, client: TestClient, tokens: dict[str, str], call_mcp: McpCaller
) -> None:
    """GET /api/raw <-> chess_get_raw_pgn : identical PGN and missing-game refusal."""
    _make_game(games_dir, "parity-raw", moves=("e4", "e5"))

    http_ok = client.get(
        "/api/raw", params={"game_id": "parity-raw"}, headers=_auth(tokens["alice"])
    )
    mcp_ok = await call_mcp("chess_get_raw_pgn", {"game_id": "parity-raw"}, tokens["alice"])
    assert http_ok.status_code == 200
    assert mcp_ok["status"] == "ok"
    assert mcp_ok["pgn"] == http_ok.json()["pgn"]

    http_missing = client.get("/api/raw", params={"game_id": "no-such-game"})
    mcp_missing = await call_mcp("chess_get_raw_pgn", {"game_id": "no-such-game"}, tokens["alice"])
    assert http_missing.status_code == 404
    assert mcp_missing["code"] == "GAME_NOT_FOUND"


async def test_clock_state_and_start_parity(
    games_dir: Path, client: TestClient, tokens: dict[str, str], call_mcp: McpCaller
) -> None:
    """GET /api/clock <-> chess_clock_state and POST .../clock/start <-> chess_clock_start."""
    _make_game(games_dir, "parity-noclock")
    http_none = client.get(
        "/api/clock", params={"game_id": "parity-noclock"}, headers=_auth(tokens["alice"])
    )
    mcp_none = await call_mcp("chess_clock_state", {"game_id": "parity-noclock"}, tokens["alice"])
    assert http_none.status_code == 200
    assert http_none.json()["clock"] is None and mcp_none["clock"] is None

    http_no_clk = client.post(
        "/api/games/parity-noclock/clock/start", headers=_auth(tokens["alice"])
    )
    mcp_no_clk = await call_mcp("chess_clock_start", {"game_id": "parity-noclock"}, tokens["alice"])
    assert http_no_clk.status_code == 409
    assert mcp_no_clk["code"] == "NO_CLOCK"
    assert mcp_no_clk["reason"] == http_no_clk.json()["detail"]

    tc = TimeControl(format="rapid", start_seconds=300, increment_seconds=5)
    _make_game(games_dir, "parity-timed", time_control=tc)
    http_before = client.get(
        "/api/clock", params={"game_id": "parity-timed"}, headers=_auth(tokens["alice"])
    )
    mcp_before = await call_mcp("chess_clock_state", {"game_id": "parity-timed"}, tokens["alice"])
    assert http_before.status_code == 200
    http_clock = {k: v for k, v in http_before.json()["clock"].items() if k != "now_ts"}
    mcp_clock = {k: v for k, v in mcp_before["clock"].items() if k != "now_ts"}
    assert mcp_clock == http_clock
    assert mcp_clock["started"] is False
    assert mcp_clock["active"] is None

    http_start = client.post("/api/games/parity-timed/clock/start", headers=_auth(tokens["alice"]))
    assert http_start.status_code == 200
    mcp_start = await call_mcp("chess_clock_start", {"game_id": "parity-timed"}, tokens["bob"])
    assert mcp_start["status"] == "ok"
    assert mcp_start["clock"]["started"] is True
    assert mcp_start["clock"]["active"] == http_start.json()["clock"]["active"] == "white"

    _make_game(games_dir, "parity-ended", time_control=tc, moves=("e4",), resign_by="black")
    http_ended = client.post("/api/games/parity-ended/clock/start", headers=_auth(tokens["alice"]))
    mcp_ended = await call_mcp("chess_clock_start", {"game_id": "parity-ended"}, tokens["alice"])
    assert http_ended.status_code == 409
    assert mcp_ended["code"] == "INVALID_STATE"
    assert mcp_ended["reason"] == http_ended.json()["detail"]


async def test_commentary_parity(
    games_dir: Path, client: TestClient, tokens: dict[str, str], call_mcp: McpCaller
) -> None:
    """GET/POST /api/commentary <-> chess_get_commentary / chess_post_commentary."""
    _make_game(games_dir, "parity-comm", moves=("e4", "e5"))

    http_post = client.post(
        "/api/commentary",
        params={"game_id": "parity-comm"},
        json={"ply": 1, "source": "alice", "text": "Centre pris."},
        headers=_auth(tokens["alice"]),
    )
    assert http_post.status_code == 200
    mcp_post = await call_mcp(
        "chess_post_commentary",
        {"game_id": "parity-comm", "ply": 2, "source": "bob", "text": "Symetrie."},
        tokens["bob"],
    )
    assert mcp_post["status"] == "ok"

    http_all = client.get(
        "/api/commentary", params={"game_id": "parity-comm"}, headers=_auth(tokens["alice"])
    )
    mcp_all = await call_mcp("chess_get_commentary", {"game_id": "parity-comm"}, tokens["alice"])
    assert http_all.status_code == 200
    assert mcp_all["count"] == http_all.json()["count"] == 2
    assert mcp_all["entries"] == http_all.json()["entries"]

    http_ply = client.get(
        "/api/commentary",
        params={"game_id": "parity-comm", "ply": 2},
        headers=_auth(tokens["alice"]),
    )
    mcp_ply = await call_mcp(
        "chess_get_commentary", {"game_id": "parity-comm", "ply": 2}, tokens["alice"]
    )
    assert http_ply.status_code == 200
    assert mcp_ply["count"] == http_ply.json()["count"] == 1
    assert mcp_ply["entries"] == http_ply.json()["entries"]


async def test_annotations_parity(
    games_dir: Path, client: TestClient, tokens: dict[str, str], call_mcp: McpCaller
) -> None:
    """GET/POST/DELETE /api/annotations <-> chess_get/set/clear_board_annotations."""
    _make_game(games_dir, "parity-ann", moves=("e4", "e5"))

    mcp_set = await call_mcp(
        "chess_set_board_annotations",
        {"game_id": "parity-ann", "ply": 1, "shapes": [ARROW]},
        tokens["alice"],
    )
    assert mcp_set == {"status": "ok", "annotations": {"1": [ARROW]}}

    http_post = client.post(
        "/api/annotations",
        params={"game_id": "parity-ann"},
        json={"ply": 2, "shapes": [SQUARE]},
        headers=_auth(tokens["bob"]),
    )
    assert http_post.status_code == 200

    http_get = client.get(
        "/api/annotations", params={"game_id": "parity-ann"}, headers=_auth(tokens["alice"])
    )
    mcp_get = await call_mcp(
        "chess_get_board_annotations", {"game_id": "parity-ann"}, tokens["alice"]
    )
    assert http_get.status_code == 200
    assert mcp_get["annotations"] == http_get.json()["annotations"] == {"1": [ARROW], "2": [SQUARE]}

    http_del = client.delete(
        "/api/annotations",
        params={"game_id": "parity-ann", "ply": 1},
        headers=_auth(tokens["alice"]),
    )
    assert http_del.status_code == 200
    mcp_after_del = await call_mcp(
        "chess_get_board_annotations", {"game_id": "parity-ann"}, tokens["alice"]
    )
    assert mcp_after_del["annotations"] == http_del.json()["annotations"] == {"2": [SQUARE]}

    mcp_clear = await call_mcp(
        "chess_clear_board_annotations", {"game_id": "parity-ann"}, tokens["bob"]
    )
    http_after_clear = client.get(
        "/api/annotations", params={"game_id": "parity-ann"}, headers=_auth(tokens["alice"])
    )
    assert mcp_clear == {"status": "ok", "annotations": {}}
    assert http_after_clear.json()["annotations"] == {}


async def test_elo_parity(
    games_dir: Path, client: TestClient, tokens: dict[str, str], call_mcp: McpCaller
) -> None:
    """GET /api/elo <-> chess_get_elo : identical ratings and update history."""
    _make_game(games_dir, "parity-elo", moves=("e4", "e5"), rated=True, resign_by="black")

    mcp_elo = await call_mcp("chess_get_elo", {"include_history": True}, tokens["alice"])
    http_elo = client.get("/api/elo", headers=_auth(tokens["alice"]))
    assert http_elo.status_code == 200
    assert mcp_elo["status"] == "ok"

    http_board = [(p["name"], p["rating"], p["games"]) for p in http_elo.json()["players"]]
    mcp_board = [(p["name"], p["rating"], p["games"]) for p in mcp_elo["players"]]
    assert mcp_board == http_board
    assert len(mcp_board) == 2
    assert mcp_elo["history"] == http_elo.json()["history"]


async def test_repertoire_coach_parity(
    games_dir: Path, client: TestClient, tokens: dict[str, str], call_mcp: McpCaller
) -> None:
    """GET /api/me/repertoire/{color}/chapters & /explain <-> MCP coach repertoire twins."""
    repertoire.write(games_dir, "alice", "white", REPERTOIRE_PGN, if_match=None)

    http_ch = client.get("/api/me/repertoire/white/chapters", headers=_auth(tokens["alice"]))
    mcp_ch = await call_mcp("chess_list_repertoire_chapters", {"color": "white"}, tokens["alice"])
    assert http_ch.status_code == 200
    assert mcp_ch == {"status": "ok", **http_ch.json()}

    board = chess.Board()
    for san in ("e4", "c6", "d4", "d5"):
        board.push_san(san)
    fen = board.fen()

    http_ex = client.get(
        "/api/me/repertoire/white/explain",
        params={"fen": fen},
        headers=_auth(tokens["alice"]),
    )
    mcp_ex = await call_mcp(
        "chess_explain_repertoire_position",
        {"color": "white", "fen": fen},
        tokens["alice"],
    )
    assert http_ex.status_code == 200
    assert mcp_ex == {"status": "ok", **http_ex.json()}

    # Anonymous refusal parity
    assert client.get("/api/me/repertoire/white/chapters").status_code == 401
    assert (await call_mcp("chess_list_repertoire_chapters", {"color": "white"}, None))[
        "code"
    ] == "UNAUTHENTICATED"

    # Missing repertoire refusal parity
    assert (
        client.get("/api/me/repertoire/white/chapters", headers=_auth(tokens["bob"])).status_code
        == 404
    )
    assert (await call_mcp("chess_list_repertoire_chapters", {"color": "white"}, tokens["bob"]))[
        "code"
    ] == "NOT_FOUND"

    # Invalid FEN refusal parity
    assert (
        client.get(
            "/api/me/repertoire/white/explain",
            params={"fen": "not-a-fen"},
            headers=_auth(tokens["alice"]),
        ).status_code
        == 422
    )
    assert (
        await call_mcp(
            "chess_explain_repertoire_position",
            {"color": "white", "fen": "not-a-fen"},
            tokens["alice"],
        )
    )["code"] == "INVALID_FEN"


async def test_engine_live_guard_parity_without_stockfish(
    games_dir: Path,
    client: TestClient,
    tokens: dict[str, str],
    call_mcp: McpCaller,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """GET /api/engine/live <-> chess_analyze_position : guard refuses before Stockfish."""
    engine_calls = 0

    def _forbid_stockfish(*_args: Any, **_kwargs: Any) -> Any:
        nonlocal engine_calls
        engine_calls += 1
        raise AssertionError("Stockfish must not be invoked when the engine guard refuses")

    monkeypatch.setattr(viewer_realtime, "analyze_position", _forbid_stockfish)
    monkeypatch.setattr(mcp_analysis, "analyze_position", _forbid_stockfish)

    # 14 plies (> OPENING_PLIES_IGNORED=12) so free-FEN matching also triggers the guard.
    live = _make_game(
        games_dir,
        "parity-live",
        moves=(
            "e4",
            "e5",
            "Nf3",
            "Nc6",
            "Bb5",
            "a6",
            "Ba4",
            "Nf6",
            "O-O",
            "Be7",
            "Re1",
            "b5",
            "Bb3",
            "d6",
        ),
    )
    _make_game(games_dir, "parity-done", moves=("d4", "d5"), resign_by="black")
    live_fen = live.board.fen()

    # Refusal by in-progress game_id
    http_live = client.get(
        "/api/engine/live",
        params={"game_id": "parity-live", "viewer": "spectator"},
        headers=_auth(tokens["alice"]),
    )
    mcp_live = await call_mcp("chess_analyze_position", {"game_id": "parity-live"}, tokens["alice"])
    assert http_live.status_code == 403
    assert http_live.json()["detail"] == viewer_realtime.ENGINE_REFUSED
    assert mcp_live["status"] == "error"
    assert mcp_live["code"] == "ENGINE_FORBIDDEN_INPROGRESS"
    assert mcp_live["matched_game_id"] == "parity-live"

    # Refusal by free FEN matching an in-progress game (even when naming a finished game in HTTP)
    http_fen = client.get(
        "/api/engine/live",
        params={"game_id": "parity-done", "fen": live_fen, "viewer": "spectator"},
        headers=_auth(tokens["alice"]),
    )
    mcp_fen = await call_mcp("chess_analyze_position", {"fen": live_fen}, tokens["alice"])
    assert http_fen.status_code == 403
    assert mcp_fen["code"] == "ENGINE_FORBIDDEN_INPROGRESS"
    assert mcp_fen["matched_game_id"] == "parity-live"

    # Missing game refusal
    http_missing = client.get(
        "/api/engine/live",
        params={"game_id": "no-such-game", "viewer": "spectator"},
        headers=_auth(tokens["alice"]),
    )
    mcp_missing = await call_mcp(
        "chess_analyze_position", {"game_id": "no-such-game"}, tokens["alice"]
    )
    assert http_missing.status_code == 404
    assert mcp_missing["code"] == "GAME_NOT_FOUND"

    assert engine_calls == 0
