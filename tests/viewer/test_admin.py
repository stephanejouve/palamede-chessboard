"""Administration of the accounts from the page (#362, PR 2). Players named by function."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from palamede_chessboard import cli_players
from palamede_chessboard.players import admin_log, registry
from palamede_chessboard.players.tokens import parse_token
from palamede_chessboard.viewer import session
from palamede_chessboard.viewer.routers import admin

ADMIN, PLAYER, OTHER = "owner", "player", "other-player"
ORIGIN = {"Origin": "https://testserver"}


@pytest.fixture
def tokens(games_dir: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    monkeypatch.delenv(registry.REGISTRY_ENV, raising=False)
    monkeypatch.setattr(admin, "WRONG_PROOFS", session.RateLimit(5, 60))
    for name in (ADMIN, PLAYER, OTHER):
        registry.add_player(games_dir, name, kind="human")
    registry.set_admin(games_dir, ADMIN, admin=True)
    return {
        "admin": registry.issue_token(games_dir, ADMIN, label="laptop", token_class="browser"),
        "proof": registry.issue_token(games_dir, ADMIN, label="spare", token_class="recovery"),
        "player": registry.issue_token(games_dir, PLAYER, label="cli"),
        "player_proof": registry.issue_token(
            games_dir, PLAYER, label="spare", token_class="recovery"
        ),
    }


def _as(token: str) -> dict:
    return {"Authorization": f"Bearer {token}", **ORIGIN}


def _post(client: TestClient, path: str, token: str, proof: str) -> object:
    return client.post(path, json={"recovery": proof}, headers=_as(token))


def _game(games_dir: Path, name: str) -> None:
    (games_dir / f"{name}.pgn").write_text(
        f'[White "{name}"]\n[Black "bot-maia-1100"]\n[Result "*"]\n\n*\n', encoding="utf-8"
    )


def test_only_an_administrator_lists_the_accounts(client: TestClient, tokens: dict) -> None:
    assert client.get("/api/admin/players").status_code == 401
    assert client.get("/api/admin/players", headers=_as(tokens["player"])).status_code == 403
    r = client.get("/api/admin/players", headers=_as(tokens["admin"]))
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    listed = {p["player_id"]: p for p in r.json()["players"]}
    assert set(listed) == {ADMIN, PLAYER, OTHER}
    assert listed[ADMIN]["admin"] and not listed[PLAYER]["admin"]
    assert "sha256" not in r.text


def test_in_games_tells_which_accounts_cannot_be_deleted(
    client: TestClient, tokens: dict, games_dir: Path
) -> None:
    _game(games_dir, PLAYER)
    r = client.get("/api/admin/players", headers=_as(tokens["admin"]))
    listed = {p["player_id"]: p["in_games"] for p in r.json()["players"]}
    assert listed == {ADMIN: False, PLAYER: True, OTHER: False}


def test_every_action_asks_the_administrator_s_own_recovery_token(
    client: TestClient, tokens: dict, games_dir: Path
) -> None:
    path = f"/api/admin/players/{OTHER}/disable"
    assert _post(client, path, tokens["admin"], tokens["player_proof"]).status_code == 403
    assert _post(client, path, tokens["admin"], tokens["admin"]).status_code == 403
    assert _post(client, path, tokens["player"], tokens["player_proof"]).status_code == 403
    assert admin_log.entries(games_dir) == []
    assert not {p["player_id"]: p for p in registry.list_players(games_dir)}[OTHER]["disabled"]
    r = _post(client, path, tokens["admin"], tokens["proof"])
    assert r.status_code == 200
    assert r.json() == {"admin": ADMIN, "action": "disable", "target": OTHER}


def test_actions_answer_only_to_the_page(client: TestClient, tokens: dict) -> None:
    r = client.post(
        f"/api/admin/players/{OTHER}/disable",
        json={"recovery": tokens["proof"]},
        headers={"Authorization": f"Bearer {tokens['admin']}"},
    )
    assert r.status_code == 403


def test_disable_enable_delete_are_journaled_without_secrets(
    client: TestClient, tokens: dict, games_dir: Path
) -> None:
    for action in ("disable", "enable", "delete"):
        r = _post(client, f"/api/admin/players/{OTHER}/{action}", tokens["admin"], tokens["proof"])
        assert r.status_code == 200, action
    assert [p["player_id"] for p in registry.list_players(games_dir)] == [ADMIN, PLAYER]
    journal = admin_log.entries(games_dir)
    assert [(e["admin"], e["action"], e["target"]) for e in journal] == [
        (ADMIN, "disable", OTHER),
        (ADMIN, "enable", OTHER),
        (ADMIN, "delete", OTHER),
    ]
    text = admin_log.log_path(games_dir).read_text(encoding="utf-8")
    assert "plm_" not in text and "sha256" not in text


def test_a_disabled_account_loses_its_session(
    client: TestClient, tokens: dict, games_dir: Path
) -> None:
    r = _post(client, f"/api/admin/players/{PLAYER}/disable", tokens["admin"], tokens["proof"])
    assert r.status_code == 200
    assert client.get("/api/me", headers=_as(tokens["player"])).status_code == 401


def test_an_account_a_game_names_is_not_deleted_nor_journaled(
    client: TestClient, tokens: dict, games_dir: Path
) -> None:
    _game(games_dir, PLAYER)
    r = _post(client, f"/api/admin/players/{PLAYER}/delete", tokens["admin"], tokens["proof"])
    assert r.status_code == 409
    assert admin_log.entries(games_dir) == []


def test_not_on_one_s_own_account(client: TestClient, tokens: dict) -> None:
    for action in ("disable", "delete"):
        r = _post(client, f"/api/admin/players/{ADMIN}/{action}", tokens["admin"], tokens["proof"])
        assert r.status_code == 409, action


def test_revoke_one_token_of_an_account(client: TestClient, tokens: dict, games_dir: Path) -> None:
    token_id = parse_token(tokens["player"])[0]  # type: ignore[index]
    base = f"/api/admin/players/{PLAYER}/tokens"
    other_id = parse_token(tokens["proof"])[0]  # type: ignore[index]
    assert (
        _post(client, f"{base}/{other_id}/revoke", tokens["admin"], tokens["proof"]).status_code
        == 404
    )
    r = _post(client, f"{base}/{token_id}/revoke", tokens["admin"], tokens["proof"])
    assert r.status_code == 200
    assert registry.verify_token(games_dir, tokens["player"]) is None
    assert admin_log.entries(games_dir)[-1]["token_id"] == token_id


def test_unknown_account_is_a_404(client: TestClient, tokens: dict) -> None:
    for name in ("nobody", "../x"):
        r = _post(client, f"/api/admin/players/{name}/disable", tokens["admin"], tokens["proof"])
        assert r.status_code == 404, name


def test_an_action_the_journal_cannot_record_is_refused(
    client: TestClient, tokens: dict, games_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*_args: object, **_kwargs: object) -> None:
        raise registry.RegistryError("disk full")

    monkeypatch.setattr(admin_log, "record", broken)
    r = _post(client, f"/api/admin/players/{OTHER}/disable", tokens["admin"], tokens["proof"])
    assert r.status_code == 503
    assert not {p["player_id"]: p for p in registry.list_players(games_dir)}[OTHER]["disabled"]


def test_five_wrong_proofs_then_429(client: TestClient, tokens: dict) -> None:
    path = f"/api/admin/players/{OTHER}/disable"
    for _ in range(5):
        assert _post(client, path, tokens["admin"], tokens["player_proof"]).status_code == 403
    assert _post(client, path, tokens["admin"], tokens["proof"]).status_code == 429


def test_the_flag_is_fail_closed(games_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(registry.REGISTRY_ENV, raising=False)
    registry.add_player(games_dir, "agent-x", kind="agent")
    with pytest.raises(registry.RegistryError, match="not human"):
        registry.set_admin(games_dir, "agent-x", admin=True)
    assert not registry.is_admin({"kind": "human", "admin": "yes"})
    assert not registry.is_admin({"kind": "agent", "admin": True})
    assert not registry.is_admin({"kind": "human", "admin": True, "disabled": "2026-11-28"})
    assert registry.is_admin({"kind": "human", "admin": True})


def test_cli_admin(games_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(registry.REGISTRY_ENV, raising=False)
    monkeypatch.setenv("MCP_CHESSBOARD_GAMES_DIR", str(games_dir))
    registry.add_player(games_dir, ADMIN, kind="human")
    assert cli_players.main(["admin", ADMIN]) == 0
    assert registry.list_players(games_dir)[0]["admin"]
    assert cli_players.main(["admin", ADMIN, "--remove"]) == 0
    assert not registry.list_players(games_dir)[0]["admin"]
