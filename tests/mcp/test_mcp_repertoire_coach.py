"""The coach's repertoire tools over MCP (#407, PR 3) : closed without a valid token."""

from __future__ import annotations

from pathlib import Path

import chess
import pytest

from palamede_chessboard import mcp_chessboard_server, repertoire
from palamede_chessboard.mcp_chessboard_server import call_tool
from palamede_chessboard.players import registry
from tests.mcp.conftest import _decode

CHAPTER = "1. e4 c6 2. d4 d5 3. e5 ( 3. f3? ) 3... Bf5 *"


@pytest.fixture
def tokens(games_dir: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    monkeypatch.delenv(registry.REGISTRY_ENV, raising=False)
    issued = {}
    for pid in ("stephane", "leader"):
        registry.add_player(games_dir, pid, kind="human")
        issued[pid] = registry.issue_token(games_dir, pid, label="tests")
    repertoire.write(games_dir, "stephane", "white", CHAPTER, if_match=None)
    return issued


@pytest.fixture
def as_token(monkeypatch: pytest.MonkeyPatch):
    def use(value: str | None) -> None:
        headers = {"authorization": f"Bearer {value}"} if value else {}
        monkeypatch.setattr(mcp_chessboard_server, "_request_headers", lambda: headers)

    return use


async def _call(name: str, arguments: dict) -> dict:
    return _decode(await call_tool(name, arguments))


@pytest.mark.parametrize(
    ("tool", "arguments"),
    [
        ("chess_list_repertoire_chapters", {"color": "white"}),
        ("chess_explain_repertoire_position", {"color": "white", "fen": chess.STARTING_FEN}),
    ],
)
@pytest.mark.parametrize("token", [None, "plm_inconnu"])
async def test_refused_without_a_valid_token(
    tokens, as_token, tool: str, arguments: dict, token
) -> None:
    as_token(token)
    got = await _call(tool, arguments)
    assert got["status"] == "error" and got["code"] == "UNAUTHENTICATED"


async def test_the_token_s_player_s_lines_and_nobody_else_s(tokens, as_token) -> None:
    as_token(tokens["stephane"])
    got = await _call("chess_list_repertoire_chapters", {"color": "white"})
    assert got["status"] == "ok"
    assert [line["moves"] for line in got["lines"]] == [
        "1. e4 c6 2. d4 d5 3. e5 Bf5",
        "1. e4 c6 2. d4 d5 3. f3",
    ]
    as_token(tokens["leader"])
    other = await _call("chess_list_repertoire_chapters", {"color": "white"})
    assert other["status"] == "error" and other["code"] == "NOT_FOUND"


async def test_explain_and_its_refusals(tokens, as_token) -> None:
    as_token(tokens["stephane"])
    board = chess.Board()
    for san in ("e4", "c6", "d4", "d5"):
        board.push_san(san)
    got = await _call("chess_explain_repertoire_position", {"color": "white", "fen": board.fen()})
    assert got["status"] == "ok" and {m["san"]: m["role"] for m in got["moves"]} == {
        "e5": "repertoire",
        "f3": "avoid",
    }
    bad = await _call(
        "chess_explain_repertoire_position", {"color": "white", "fen": "n'importe quoi"}
    )
    assert bad["code"] == "INVALID_FEN"
    colour = await _call("chess_list_repertoire_chapters", {"color": "green"})
    assert colour["code"] == "INVALID_COLOR"


async def test_explain_without_a_repertoire_is_not_found_never_an_invalid_fen(
    tokens, as_token
) -> None:
    # A valid FEN, no repertoire : NotFound is a ValueError, so the order of the
    # handler's except clauses decides between NOT_FOUND and INVALID_FEN (Admin, #412).
    as_token(tokens["leader"])
    got = await _call(
        "chess_explain_repertoire_position", {"color": "white", "fen": chess.STARTING_FEN}
    )
    assert got["status"] == "error" and got["code"] == "NOT_FOUND"
    as_token(tokens["stephane"])
    black = await _call(
        "chess_explain_repertoire_position", {"color": "black", "fen": chess.STARTING_FEN}
    )
    assert black["code"] == "NOT_FOUND"


@pytest.mark.parametrize("fen", ["", "x" * 121, 42, None])
async def test_explain_bounds_the_fen_as_http_does(tokens, as_token, fen) -> None:
    as_token(tokens["stephane"])
    arguments = {"color": "white"} if fen is None else {"color": "white", "fen": fen}
    got = await _call("chess_explain_repertoire_position", arguments)
    assert got["code"] == "INVALID_FEN"
