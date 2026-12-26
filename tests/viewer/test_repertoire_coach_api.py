"""The coach's repertoire reads over HTTP (#407, PR 3) : the token's player's only."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

import chess
import pytest
from fastapi.testclient import TestClient

from palamede_chessboard.players import registry

CHAPTER = """[Event "Caro-Kann"]
[Result "*"]

1. e4 c6 2. d4 d5 3. e5 { L'avance. } ( 3. f3? ) 3... Bf5 *
"""
CHAPTERS = "/api/me/repertoire/white/chapters"


def _explain(fen: str) -> str:
    return "/api/me/repertoire/white/explain?fen=" + quote(fen)


@pytest.fixture
def tokens(games_dir: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    monkeypatch.delenv(registry.REGISTRY_ENV, raising=False)
    issued = {}
    for pid in ("stephane", "leader"):
        registry.add_player(games_dir, pid, kind="human")
        issued[pid] = registry.issue_token(games_dir, pid, label="tests")
    return issued


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def stored(client: TestClient, tokens: dict) -> None:
    r = client.put(
        "/api/me/repertoire/white", json={"pgn": CHAPTER}, headers=_auth(tokens["stephane"])
    )
    assert r.status_code == 200, r.text


@pytest.mark.parametrize("path", [CHAPTERS, _explain(chess.STARTING_FEN)])
def test_an_account_token_is_needed(client: TestClient, tokens: dict, path: str) -> None:
    assert client.get(path).status_code == 401


def test_the_lines_of_the_token_s_player(client: TestClient, tokens: dict, stored: None) -> None:
    r = client.get(CHAPTERS, headers=_auth(tokens["stephane"]))
    assert r.status_code == 200, r.text
    assert [line["moves"] for line in r.json()["lines"]] == [
        "1. e4 c6 2. d4 d5 3. e5 Bf5",
        "1. e4 c6 2. d4 d5 3. f3",
    ]
    # Another player has none : 404, never the first one's.
    assert client.get(CHAPTERS, headers=_auth(tokens["leader"])).status_code == 404


def test_explain_a_position(client: TestClient, tokens: dict, stored: None) -> None:
    board = chess.Board()
    for san in ("e4", "c6", "d4", "d5"):
        board.push_san(san)
    r = client.get(_explain(board.fen()), headers=_auth(tokens["stephane"]))
    assert r.status_code == 200, r.text
    body = r.json()
    assert {m["san"]: m["role"] for m in body["moves"]} == {"e5": "repertoire", "f3": "avoid"}
    assert body["review"] == "new" and body["in_repertoire"] is True


def test_explain_without_a_repertoire_is_404_never_422(
    client: TestClient, tokens: dict, stored: None
) -> None:
    # A valid FEN, no repertoire for this player or colour : 404 (NotFound is a ValueError).
    assert (
        client.get(_explain(chess.STARTING_FEN), headers=_auth(tokens["leader"])).status_code == 404
    )
    black = "/api/me/repertoire/black/explain?fen=" + quote(chess.STARTING_FEN)
    assert client.get(black, headers=_auth(tokens["stephane"])).status_code == 404


def test_a_fen_past_the_bound_is_422(client: TestClient, tokens: dict, stored: None) -> None:
    assert client.get(_explain("x" * 121), headers=_auth(tokens["stephane"])).status_code == 422


def test_an_unreadable_fen_is_422(client: TestClient, tokens: dict, stored: None) -> None:
    r = client.get(_explain("pas une position"), headers=_auth(tokens["stephane"]))
    assert r.status_code == 422 and "FEN illisible" in r.json()["detail"]
