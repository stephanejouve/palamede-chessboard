"""Unified hardware status bar (#147 step 5, #298, #396).

Covers :
* Backend ``HardwareStatusStore`` (default ``mouse``, ``chessnut`` update,
  TTL expiry, placement comparison, zero PII validation).
* HTTP routes ``POST`` / ``GET /api/hardware/status`` (auth, isolation per
  player, 422 on invalid FEN or extra fields, ``no-store``, TTL fallback).
* Viewer HTML/JS/CSS contracts (header pill next to ``#drawer-btn``, Tablier
  tokens, responsive rules, ``#flip-btn``, Chessconnect and SSE hooks).
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import chess
import pytest
from fastapi.testclient import TestClient

from palamede_chessboard.players import registry
from palamede_chessboard.viewer import hardware
from palamede_chessboard.viewer.models import TEMPLATES_DIR

AFTER_E4 = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1"
AFTER_E4_PLACEMENT = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR"


def _js(name: str) -> str:
    return (TEMPLATES_DIR / "viewer" / name).read_text(encoding="utf-8")


def _body(source: str, name: str) -> str:
    start = source.index(f"function {name}(")
    end = source.index("\n}\n", start)
    return source[start:end]


@pytest.fixture(autouse=True)
def _clean_store() -> None:
    hardware.STORE.clear()
    yield
    hardware.STORE.clear()


@pytest.fixture
def tokens(games_dir: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    monkeypatch.delenv(registry.REGISTRY_ENV, raising=False)
    issued = {}
    for pid in ("stephane", "cilou"):
        registry.add_player(games_dir, pid, kind="human")
        issued[pid] = registry.issue_token(games_dir, pid, label="tests")
    return issued


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_store_default_update_and_ttl_expiry() -> None:
    store = hardware.HardwareStatusStore(ttl_seconds=15.0)
    assert store.get("stephane", now=100.0) == {
        "source": "mouse",
        "sync": "disconnected",
        "fen": None,
        "active": False,
        "ttl_seconds": 15,
    }
    saved = store.update(
        "stephane", source="chessnut", sync="synced", fen=AFTER_E4_PLACEMENT, now=100.0
    )
    assert saved["source"] == "chessnut"
    assert saved["sync"] == "synced"
    assert saved["fen"] == AFTER_E4_PLACEMENT
    assert saved["active"] is True
    assert store.get("stephane", now=114.9)["active"] is True
    expired = store.get("stephane", now=115.0)
    assert expired["source"] == "mouse"
    assert expired["sync"] == "disconnected"
    assert expired["active"] is False


def test_store_disconnect_or_mouse_clears_entry() -> None:
    store = hardware.HardwareStatusStore(ttl_seconds=15.0)
    store.update("stephane", source="chessnut", sync="synced", fen=AFTER_E4, now=10.0)
    cleared = store.update("stephane", source="mouse", sync="disconnected", now=11.0)
    assert cleared["active"] is False
    assert store.get("stephane", now=12.0)["source"] == "mouse"


def test_placements_match_handles_full_fen_and_placement_only() -> None:
    assert hardware.placements_match(AFTER_E4_PLACEMENT, AFTER_E4) is True
    assert hardware.placements_match(AFTER_E4, AFTER_E4_PLACEMENT) is True
    assert hardware.placements_match(chess.STARTING_FEN, AFTER_E4) is False
    assert hardware.placements_match(None, AFTER_E4) is None
    assert hardware.placements_match(AFTER_E4, None) is None


def test_hardware_api_auth_isolation_and_ttl(
    client: TestClient, tokens: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    assert client.get("/api/hardware/status").status_code == 401
    assert (
        client.post(
            "/api/hardware/status", json={"source": "chessnut", "sync": "synced"}
        ).status_code
        == 401
    )

    clock = {"now": 500.0}
    monkeypatch.setattr(hardware.STORE, "_now", lambda: clock["now"])

    default = client.get("/api/hardware/status", headers=_auth(tokens["stephane"]))
    assert default.status_code == 200
    assert default.headers["cache-control"] == "no-store"
    assert default.json()["source"] == "mouse"
    assert default.json()["sync"] == "disconnected"

    posted = client.post(
        "/api/hardware/status",
        headers=_auth(tokens["stephane"]),
        json={"source": "chessnut", "sync": "desynced", "fen": AFTER_E4},
    )
    assert posted.status_code == 200
    assert posted.headers["cache-control"] == "no-store"
    assert posted.json()["source"] == "chessnut"
    assert posted.json()["sync"] == "desynced"
    assert posted.json()["active"] is True

    # Another player never sees someone else's board status.
    other = client.get("/api/hardware/status", headers=_auth(tokens["cilou"]))
    assert other.status_code == 200
    assert other.json()["source"] == "mouse"

    # After 15 s TTL, status reverts cleanly to mouse.
    clock["now"] = 516.0
    after_ttl = client.get("/api/hardware/status", headers=_auth(tokens["stephane"]))
    assert after_ttl.status_code == 200
    assert after_ttl.json()["source"] == "mouse"
    assert after_ttl.json()["sync"] == "disconnected"


@pytest.mark.parametrize(
    "bad_body",
    [
        {"source": "chessnut", "sync": "synced", "fen": "not-a-fen"},
        {"source": "chessnut", "sync": "synced", "mac_address": "00:11:22:33:44:55"},
        {"source": "unknown", "sync": "synced"},
        {"source": "chessnut", "sync": "unknown"},
    ],
)
def test_hardware_api_rejects_invalid_fen_or_extra_pii_fields(
    client: TestClient, tokens: dict[str, str], bad_body: dict
) -> None:
    r = client.post("/api/hardware/status", headers=_auth(tokens["stephane"]), json=bad_body)
    assert r.status_code == 422


def test_header_renders_unified_hardware_pill_and_keeps_flip_button(client: TestClient) -> None:
    page = client.get("/").text
    header_start = page.index('<div class="header"')
    header = page[header_start : page.index('<div class="layout">')]
    assert 'id="drawer-btn"' in header
    assert 'id="hw-status"' in header
    assert header.index('id="drawer-btn"') < header.index('id="hw-status"')
    assert 'data-source="mouse"' in header
    assert 'data-sync="disconnected"' in header
    assert "Souris" in header
    assert "Mode souris" in header
    assert "Connexion…" not in page
    assert 'id="flip-btn"' in page


def test_hardware_js_state_logic_and_hooks() -> None:
    hw = _js("_hardware.js.jinja")
    adapter = _js("_chessconnect.js.jinja")
    live = _js("_live.js.jinja")
    poll = _js("_poll.js.jinja")
    render = _js("_render.js.jinja")
    css = _js("_styles.css.jinja")

    assert "let HARDWARE_STATE = {" in hw
    assert (
        "const HW_LABELS = { chessnut: 'Tablier', chessconnect: 'Chessconnect', mouse: 'Souris' };"
        in hw
    )
    compute = _body(hw, "computeHardwareState")
    assert compute.index("chessconnect && chessconnect.connected") < compute.index(
        "chessnut && chessnut.active"
    )
    assert "clock && Array.isArray(clock.board_sides) && clock.board_sides.length > 0" in compute
    assert "resolveReportedSync" in compute
    assert "resolveClockSync" in compute
    resolve = _body(hw, "resolveReportedSync")
    assert "fenPlacementEqual" in resolve
    assert "if (match === false) return 'desynced';" in resolve
    assert "if (match === true) return 'synced';" in resolve
    assert "clock.held" in _body(hw, "resolveClockSync")
    assert "clock.stale_sides" in _body(hw, "resolveClockSync")

    # Chessconnect adapter v1 hooks (#396).
    assert "onConnectionChange(info)" in adapter
    assert "syncBoardFen(fen)" in adapter
    assert "setChessconnectStatus" in adapter

    # Live SSE / poll / navigation refresh hooks (#298).
    assert "pollHardwareStatus();" in live
    assert "refreshHardwareState()" in live
    assert "refreshHardwareState()" in _body(poll, "pollClock")
    assert "refreshHardwareState()" in _body(poll, "pollPositions")
    assert "refreshHardwareState()" in _body(render, "upd")

    # Tablier visual tokens and responsive rules.
    assert "--hw-on: #2e9d4a;" in css
    assert "--hw-warn: #d98a1c;" in css
    assert ".hw-pill.sync-synced" in css
    assert ".hw-pill.sync-desynced" in css
    assert ".hw-pill { margin-left: 0; flex-wrap: wrap; }" in css
    assert ".controls #flip-btn" in css


def test_compute_hardware_state_in_node() -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node binary not available")

    script = (
        "const document = { addEventListener() {}, getElementById() { return null; } };\n"
        "const POS = [];\n"
        "const CLOCK = null;\n"
        "const idx = 0;\n"
        "function gameId() { return ''; }\n"
        "function signedIn() { return false; }\n" + _js("_hardware.js.jinja") + "\n"
        f"const expected = {json.dumps(AFTER_E4)};\n"
        f"const different = {json.dumps(chess.STARTING_FEN)};\n"
        f"const samePlacement = {json.dumps(AFTER_E4_PLACEMENT)};\n"
        "const out = {\n"
        "  desynced: computeHardwareState({ connected: true, fen: different }, null, null, expected),\n"
        "  synced: computeHardwareState({ connected: true, fen: samePlacement }, null, null, expected),\n"
        "  syncedFull: computeHardwareState({ connected: true, fen: expected }, null, null, expected),\n"
        "  chessnutDesynced: computeHardwareState(\n"
        "    { connected: false, fen: null },\n"
        "    { active: true, source: 'chessnut', sync: 'synced', fen: different },\n"
        "    null,\n"
        "    expected\n"
        "  ),\n"
        "  mouse: computeHardwareState({ connected: false, fen: null }, null, null, expected),\n"
        "  clockHeld: computeHardwareState({ connected: false, fen: null }, null,\n"
        "    { board_sides: ['white'], held: true, stale_sides: [] }, expected),\n"
        "  clockStale: computeHardwareState({ connected: false, fen: null }, null,\n"
        "    { board_sides: ['white'], held: false, stale_sides: ['white'] }, expected),\n"
        "  clockOk: computeHardwareState({ connected: false, fen: null }, null,\n"
        "    { board_sides: ['white'], held: false, stale_sides: [] }, expected),\n"
        "};\n"
        "process.stdout.write(JSON.stringify(out));\n"
    )
    proc = subprocess.run([node, "-e", script], capture_output=True, text=True, check=True)
    result = json.loads(proc.stdout)

    assert result["desynced"]["source"] == "chessconnect"
    assert result["desynced"]["sync"] == "desynced"
    assert result["synced"]["source"] == "chessconnect"
    assert result["synced"]["sync"] == "synced"
    assert result["syncedFull"]["source"] == "chessconnect"
    assert result["syncedFull"]["sync"] == "synced"
    assert result["chessnutDesynced"]["source"] == "chessnut"
    assert result["chessnutDesynced"]["sync"] == "desynced"
    assert result["mouse"]["source"] == "mouse"
    assert result["mouse"]["sync"] == "disconnected"
    # The Tablier seen through the clock (no report yet) : held or stale is
    # desynced, otherwise synced (review Admin #429).
    for case, sync in (
        ("clockHeld", "desynced"),
        ("clockStale", "desynced"),
        ("clockOk", "synced"),
    ):
        assert result[case]["source"] == "chessnut", case
        assert result[case]["sync"] == sync, case
