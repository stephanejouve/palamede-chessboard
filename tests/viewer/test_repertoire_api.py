"""The player's repertoire over HTTP (#373, step 1) : owner = the token's player."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from palamede_chessboard.players import registry
from palamede_chessboard.players import tokens as token_format

CHAPTER = """[Event "Caro-Kann, echange"]
[Result "*"]

1. e4 c6 2. d4 d5 3. exd5 cxd5 4. Bd3 Nc6 5. c3 Nf6 6. Bf4 ( 6. h3 g6 ) 6... Bg4 *
"""
ALL = "/api/me/repertoire"
BLACK = "/api/me/repertoire/black"


@pytest.fixture
def tokens(games_dir: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    monkeypatch.delenv(registry.REGISTRY_ENV, raising=False)
    issued = {}
    for pid, kind in (("stephane", "human"), ("leader", "agent")):
        registry.add_player(games_dir, pid, kind=kind)
        issued[pid] = registry.issue_token(games_dir, pid, label="tests")
    issued["recovery"] = registry.issue_token(
        games_dir, "stephane", label="tests", token_class="recovery"
    )
    return issued


def _auth(token: str, **extra: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", **extra}


def _put(client: TestClient, token: str, pgn: str, if_match: str | None = None):
    headers = _auth(token) if if_match is None else _auth(token, **{"If-Match": if_match})
    return client.put(BLACK, json={"pgn": pgn}, headers=headers)


@pytest.mark.parametrize(
    ("method", "path"),
    [("get", ALL), ("get", BLACK), ("put", BLACK), ("delete", BLACK)],
)
def test_every_route_needs_an_account_token(
    client: TestClient, tokens: dict, method: str, path: str
) -> None:
    kwargs = {"json": {"pgn": CHAPTER}} if method == "put" else {}
    assert client.request(method, path, **kwargs).status_code == 401
    refused = client.request(method, path, headers=_auth(tokens["recovery"]), **kwargs)
    assert refused.status_code == 401


def test_empty_repertoire(client: TestClient, tokens: dict) -> None:
    r = client.get(ALL, headers=_auth(tokens["stephane"]))
    assert r.status_code == 200
    assert r.json() == {"player": "stephane", "colors": {"white": None, "black": None}}
    assert r.headers["cache-control"] == "no-store"
    assert client.get(BLACK, headers=_auth(tokens["stephane"])).status_code == 404


def test_import_then_export(client: TestClient, tokens: dict) -> None:
    put = _put(client, tokens["stephane"], CHAPTER)
    assert put.status_code == 200, put.text
    body = put.json()
    assert (body["player"], body["color"], body["lines"]) == ("stephane", "black", 2)
    assert body["imported"] == {"chapters": 1, "empty": 0, "duplicates": 0}
    got = client.get(BLACK, headers=_auth(tokens["stephane"]))
    assert got.status_code == 200
    assert got.text == CHAPTER
    assert got.headers["content-type"].startswith("application/x-chess-pgn")
    assert got.headers["etag"] == put.headers["etag"] == f'"{body["version"]}"'
    overview = client.get(ALL, headers=_auth(tokens["stephane"])).json()["colors"]
    assert overview["black"]["version"] == body["version"]


def test_a_study_is_merged_and_exported_as_one_game(client: TestClient, tokens: dict) -> None:
    study = (
        '[Event "S: Intro"]\n\n{ Bienvenue } *\n\n'
        '[Event "S: Echange"]\n[ECO "B13"]\n\n1. e4 c6 2. d4 d5 3. exd5 cxd5 *\n\n'
        '[Event "S: Avance"]\n[ECO "B12"]\n\n1. e4 c6 2. d4 d5 3. e5 Bf5 *\n'
    )
    put = _put(client, tokens["stephane"], study)
    assert put.status_code == 200, put.text
    body = put.json()
    assert body["imported"] == {"chapters": 3, "empty": 1, "duplicates": 0}
    assert (body["lines"], body["positions"]) == (2, 8)
    got = client.get(BLACK, headers=_auth(tokens["stephane"]))
    assert got.text.count("[Event ") == 1  # one game with variations
    assert "3. exd5 ( 3. e5 Bf5 { B12 } ) 3... cxd5 { B13 } *" in got.text
    assert got.headers["etag"] == put.headers["etag"]


def test_replace_needs_the_etag(client: TestClient, tokens: dict) -> None:
    etag = _put(client, tokens["stephane"], CHAPTER).headers["etag"]
    changed = CHAPTER.replace("( 6. h3 g6 )", "( 6. h3 g6 ) ( 6. Nf3 Bg4 )")
    assert _put(client, tokens["stephane"], changed).status_code == 428
    assert _put(client, tokens["stephane"], changed, if_match='"0000"').status_code == 412
    ok = _put(client, tokens["stephane"], changed, if_match=etag)
    assert ok.status_code == 200 and ok.json()["lines"] == 3
    assert _put(client, tokens["stephane"], CHAPTER, if_match=etag).status_code == 412


def test_invalid_pgn_is_422_and_nothing_written(client: TestClient, tokens: dict) -> None:
    r = _put(client, tokens["stephane"], "1. e4 e5 2. Ke3 *")
    assert r.status_code == 422
    assert "illisible" in r.json()["detail"]
    assert client.get(ALL, headers=_auth(tokens["stephane"])).json()["colors"]["black"] is None


def test_unknown_colour_and_extra_field_are_422(client: TestClient, tokens: dict) -> None:
    auth = _auth(tokens["stephane"])
    assert client.get("/api/me/repertoire/red", headers=auth).status_code == 422
    extra = client.put(BLACK, json={"pgn": CHAPTER, "player": "leader"}, headers=auth)
    assert extra.status_code == 422


def test_a_player_sees_only_their_own(client: TestClient, tokens: dict) -> None:
    assert _put(client, tokens["stephane"], CHAPTER).status_code == 200
    leader = _auth(tokens["leader"])
    assert client.get(ALL, headers=leader).json()["colors"]["black"] is None
    assert client.get(BLACK, headers=leader).status_code == 404


def test_delete(client: TestClient, tokens: dict) -> None:
    auth = _auth(tokens["stephane"])
    assert client.delete(BLACK, headers=auth).status_code == 404
    etag = _put(client, tokens["stephane"], CHAPTER).headers["etag"]
    assert client.delete(BLACK, headers=auth).status_code == 428
    r = client.delete(BLACK, headers=_auth(tokens["stephane"], **{"If-Match": etag}))
    assert r.status_code == 200
    assert r.json() == {"player": "stephane", "color": "black", "deleted": True}
    assert client.get(BLACK, headers=auth).status_code == 404


def test_revoked_token_loses_access_but_not_the_repertoire(
    client: TestClient, tokens: dict, games_dir: Path
) -> None:
    assert _put(client, tokens["stephane"], CHAPTER).status_code == 200
    token_id, _secret = token_format.parse_token(tokens["stephane"])
    registry.revoke_token(games_dir, "stephane", token_id)
    assert client.get(BLACK, headers=_auth(tokens["stephane"])).status_code == 401
    fresh = registry.issue_token(games_dir, "stephane", label="autre poste")
    assert client.get(BLACK, headers=_auth(fresh)).text == CHAPTER
