"""``GET /api/me/repertoire/{color}/tree`` : the repertoire to read (#407, PR 1)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from palamede_chessboard.players import registry

CHAPTER = """[Event "Caro-Kann"]
[Result "*"]

1. e4 c6 2. d4 d5 3. e5 { [%cal Gc8f5] L'avance. } ( 3. exd5 cxd5 ) 3... Bf5 *
"""
TREE = "/api/me/repertoire/black/tree"


@pytest.fixture
def tokens(games_dir: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    monkeypatch.delenv(registry.REGISTRY_ENV, raising=False)
    issued = {}
    for pid in ("stephane", "leader"):
        registry.add_player(games_dir, pid, kind="human")
        issued[pid] = registry.issue_token(games_dir, pid, label="tests")
    issued["recovery"] = registry.issue_token(
        games_dir, "stephane", label="tests", token_class="recovery"
    )
    return issued


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_an_account_token_is_needed(client: TestClient, tokens: dict) -> None:
    assert client.get(TREE).status_code == 401
    assert client.get(TREE, headers=_auth(tokens["recovery"])).status_code == 401


def test_the_stored_tree_of_the_token_s_player(client: TestClient, tokens: dict) -> None:
    put = client.put(
        "/api/me/repertoire/black", json={"pgn": CHAPTER}, headers=_auth(tokens["stephane"])
    )
    assert put.status_code == 200, put.text
    r = client.get(TREE, headers=_auth(tokens["stephane"]))
    assert r.status_code == 200, r.text
    body = r.json()
    assert (body["color"], body["version"]) == ("black", put.json()["version"])
    assert r.headers["ETag"] == f'"{body["version"]}"'
    assert r.headers["Cache-Control"] == "no-store"
    d5 = body["tree"]["children"][0]["children"][0]["children"][0]["children"][0]
    assert [c["san"] for c in d5["children"]] == ["e5", "exd5"]
    e5 = d5["children"][0]
    assert e5["comment"] == "L'avance." and e5["shapes"][0]["dest"] == "f5"


def test_another_player_reads_only_their_own(client: TestClient, tokens: dict) -> None:
    client.put("/api/me/repertoire/black", json={"pgn": CHAPTER}, headers=_auth(tokens["stephane"]))
    assert client.get(TREE, headers=_auth(tokens["leader"])).status_code == 404


def test_an_unknown_colour_is_refused(client: TestClient, tokens: dict) -> None:
    assert (
        client.get("/api/me/repertoire/green/tree", headers=_auth(tokens["stephane"])).status_code
        == 422
    )
