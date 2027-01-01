"""PR 4 of #407 (+ #320) : practice from the current study node in the viewer.

Covers :
* ``POST /api/games`` with ``starting_fen`` (keeps ``SetUp``/``FEN`` and
  server-resolved ``Opening``/``ECO`` in the PGN, refuses invalid/finished FENs).
* ``GET /api/bots`` (enabled ``bot-maia-<elo>`` agents only, zero PII, auth required).
* Contextual buttons at the bottom of the « Étude » tab (tested as text,
  matching the rest of the viewer).
"""

from __future__ import annotations

from pathlib import Path

import chess
import pytest
from fastapi.testclient import TestClient

from palamede_chessboard.chessboard_state import GameState
from palamede_chessboard.players import registry
from palamede_chessboard.viewer.models import TEMPLATES_DIR

#: Caro-Kann Advance : 1. e4 c6 2. d4 d5 3. e5 (Black to move).
CARO_KANN_ADVANCE_FEN = "rnbqkbnr/pp2pppp/2p5/3pP3/3P4/8/PPP2PPP/RNBQKBNR b KQkq - 0 3"
#: Fool's mate (already checkmate).
MATED_FEN = "rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3"
#: Illegal position (missing white king).
NO_WHITE_KING_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQ1BNR w kq - 0 1"


def _js(name: str) -> str:
    return (TEMPLATES_DIR / "viewer" / name).read_text(encoding="utf-8")


def _body(source: str, name: str) -> str:
    start = source.index(f"function {name}(")
    end = source.index("\n}\n", start)
    return source[start:end]


@pytest.fixture
def tokens(games_dir: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    monkeypatch.delenv(registry.REGISTRY_ENV, raising=False)
    issued = {}
    for pid, kind in (
        ("stephane", "human"),
        ("leader", "agent"),
        ("bot-maia-1900", "agent"),
        ("bot-maia-1100", "agent"),
        ("bot-other", "agent"),
        ("bot-maia-1500", "agent"),
    ):
        registry.add_player(games_dir, pid, kind=kind)
        issued[pid] = registry.issue_token(games_dir, pid, label="tests")
    registry.disable_player(games_dir, "bot-maia-1500")
    return issued


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_list_bots_requires_auth(client: TestClient, tokens: dict[str, str]) -> None:
    assert client.get("/api/bots").status_code == 401


def test_list_bots_returns_only_enabled_maia_agents_sorted_by_elo(
    client: TestClient, tokens: dict[str, str]
) -> None:
    r = client.get("/api/bots", headers=_auth(tokens["stephane"]))
    assert r.status_code == 200
    assert r.headers["cache-control"] == "no-store"
    bots = r.json()["bots"]
    assert [b["player_id"] for b in bots] == ["bot-maia-1100", "bot-maia-1900"]
    assert [b["elo"] for b in bots] == [1100, 1900]
    for bot in bots:
        assert set(bot) == {"player_id", "display_name", "elo"}


def test_create_game_with_starting_fen_keeps_fen_and_opening(
    client: TestClient, tokens: dict[str, str], games_dir: Path
) -> None:
    r = client.post(
        "/api/games",
        headers=_auth(tokens["stephane"]),
        json={
            "opponent": "bot-maia-1100",
            "color": "black",
            "rated": False,
            "starting_fen": CARO_KANN_ADVANCE_FEN,
            "time_control": {"format": "unrated"},
        },
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["color"] == "black"
    state = GameState.load(body["game_id"], games_dir=games_dir)
    assert state.metadata.rated is False
    assert (state.metadata.white, state.metadata.black) == ("bot-maia-1100", "stephane")
    assert state.board.fen() == CARO_KANN_ADVANCE_FEN
    assert state.metadata.eco == "B12"
    assert state.metadata.opening and "Caro-Kann" in state.metadata.opening
    raw = state.raw_pgn()
    assert '[SetUp "1"]' in raw
    assert f'[FEN "{CARO_KANN_ADVANCE_FEN}"]' in raw
    assert f'[ECO "{state.metadata.eco}"]' in raw
    assert f'[Opening "{state.metadata.opening}"]' in raw


def test_create_game_with_standard_starting_fen_omits_setup_header(
    client: TestClient, tokens: dict[str, str], games_dir: Path
) -> None:
    r = client.post(
        "/api/games",
        headers=_auth(tokens["stephane"]),
        json={
            "opponent": "bot-maia-1100",
            "color": "white",
            "rated": False,
            "starting_fen": chess.STARTING_FEN,
        },
    )
    assert r.status_code == 201, r.text
    state = GameState.load(r.json()["game_id"], games_dir=games_dir)
    assert '[SetUp "1"]' not in state.raw_pgn()


@pytest.mark.parametrize("bad_fen", ["not-a-fen", NO_WHITE_KING_FEN, MATED_FEN])
def test_create_game_refuses_invalid_or_over_starting_fen(
    client: TestClient, tokens: dict[str, str], games_dir: Path, bad_fen: str
) -> None:
    r = client.post(
        "/api/games",
        headers=_auth(tokens["stephane"]),
        json={
            "opponent": "bot-maia-1100",
            "color": "white",
            "rated": False,
            "starting_fen": bad_fen,
        },
    )
    assert r.status_code == 422
    assert list(games_dir.glob("*.pgn")) == []


def test_create_game_with_starting_fen_keeps_human_only_rule_for_bots(
    client: TestClient, tokens: dict[str, str], games_dir: Path
) -> None:
    r = client.post(
        "/api/games",
        headers=_auth(tokens["leader"]),
        json={
            "opponent": "bot-maia-1100",
            "color": "white",
            "rated": False,
            "starting_fen": CARO_KANN_ADVANCE_FEN,
        },
    )
    assert r.status_code == 422
    assert "humain" in r.json()["detail"]
    assert list(games_dir.glob("*.pgn")) == []


def test_study_tab_has_review_here_and_maia_buttons(client: TestClient) -> None:
    page = client.get("/").text
    study_start = page.index('data-panel="study"')
    study = page[study_start : page.index("</section>", study_start)]
    assert 'id="study-actions" hidden' in study
    assert 'id="study-review-here">🎯 Réviser depuis ici</button>' in study
    assert 'id="study-play-maia">🤖 Jouer vs Maia</button>' in study
    assert 'id="study-maia-bot"' in study
    assert study.index('id="captures"') < study.index('id="study-actions"')


def test_study_actions_wire_review_from_node_and_maia_game() -> None:
    actions = _js("_study_actions.js.jinja")
    review_fn = _body(actions, "reviewFromStudy")
    assert "PENDING_REVIEW_PREFIX = readPrefix();" in review_fn
    assert "startReview(color, null);" in review_fn

    review_js = _js("_review.js.jinja")
    start = _body(review_js, "startReview")
    assert "POS = [{ fen: START_FEN }].concat(prefix); idx = POS.length - 1;" in start
    assert "PENDING_REVIEW_PREFIX = [];" in start  # consumed once
    # « Recommencer » keeps it
    assert "PENDING_REVIEW_PREFIX = REVIEW.startPrefix || [];" in review_js

    maia_fn = _body(actions, "playMaiaFromStudy")
    assert "repFetch('POST', '/api/games'" in maia_fn
    assert "opponent: bot" in maia_fn
    assert "color," in maia_fn
    assert "rated: false" in maia_fn
    assert "starting_fen: fen" in maia_fn
    assert "selectGame(got.data.game_id);" in maia_fn

    render_fn = _body(actions, "renderStudyActions")
    assert "hasAvoidOnPath()" in render_fn
    assert "hasReviewContinuation(POS[idx].node)" in render_fn
    assert "!MAIA_BOTS.length" in render_fn
