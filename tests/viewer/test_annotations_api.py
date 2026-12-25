"""The coach's board shapes over HTTP (#395, PR 2) : read by anyone, written
by a commenter of the game, as a comment."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from palamede_chessboard.chessboard_state import GameMetadata, GameState, TimeControl
from palamede_chessboard.players import registry

URL = "/api/annotations?game_id=viewer-test"
BODY = {"ply": 1, "shapes": [{"orig": "g1", "dest": "f3", "brush": "green"}]}


def _token(games_dir: Path, player: str) -> dict[str, str]:
    registry.add_player(games_dir, player, kind="agent")
    return {"Authorization": f"Bearer {registry.issue_token(games_dir, player, label='tests')}"}


@pytest.fixture(autouse=True)
def _game(games_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(registry.REGISTRY_ENV, raising=False)
    meta = GameMetadata(
        game_id="viewer-test",
        white="leader",
        black="junior",
        arbiter="admin",
        spectators=["cd"],
        time_control=TimeControl(format="unrated"),
    )
    GameState.create(meta, games_dir=games_dir).play_move("e4")


def _drawn(client: TestClient) -> dict:
    return client.get(URL).json()["annotations"]


@pytest.mark.parametrize("player", ["leader", "admin", "cd"])
def test_a_commenter_draws_and_anyone_reads(
    client: TestClient, games_dir: Path, player: str
) -> None:
    r = client.post(URL, json=BODY, headers=_token(games_dir, player))
    assert r.status_code == 200, r.text
    assert r.json() == {"game_id": "viewer-test", "annotations": {"1": BODY["shapes"]}}
    assert _drawn(client) == {"1": BODY["shapes"]}  # no token to read, like the commentary


def test_no_token_or_a_stranger_writes_nothing(client: TestClient, games_dir: Path) -> None:
    no_token = client.post(URL, json=BODY)
    assert no_token.status_code == 401 and no_token.headers["WWW-Authenticate"] == "Bearer"
    stranger = client.post(URL, json=BODY, headers=_token(games_dir, "patrice"))
    assert stranger.status_code == 403 and "NOT_ALLOWED" in stranger.json()["detail"]
    assert client.delete(URL, headers=_token(games_dir, "patrice2")).status_code == 403
    assert _drawn(client) == {}


def test_out_of_bounds_is_422_and_unknown_game_404(client: TestClient, games_dir: Path) -> None:
    auth = _token(games_dir, "leader")
    bad = client.post(
        URL, json={"ply": 1, "shapes": [{"orig": "z9", "brush": "green"}]}, headers=auth
    )
    assert bad.status_code == 422 and "orig must be a square" in bad.json()["detail"]
    late = client.post(URL, json={"ply": 5, "shapes": BODY["shapes"]}, headers=auth)
    assert late.status_code == 422
    extra = client.post(URL, json={**BODY, "label": "x"}, headers=auth)
    assert extra.status_code == 422
    assert client.post("/api/annotations?game_id=nope", json=BODY, headers=auth).status_code == 404
    assert _drawn(client) == {}


def test_delete_a_ply_or_all(client: TestClient, games_dir: Path) -> None:
    auth = _token(games_dir, "junior")
    client.post(URL, json=BODY, headers=auth)
    client.post(URL, json={"ply": 0, "shapes": [{"orig": "e2", "brush": "red"}]}, headers=auth)
    assert set(client.delete(URL + "&ply=1", headers=auth).json()["annotations"]) == {"0"}
    assert client.delete(URL, headers=auth).json()["annotations"] == {}
    assert _drawn(client) == {}
