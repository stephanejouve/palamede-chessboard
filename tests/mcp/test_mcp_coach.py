"""The coach MCP tools (#265) : exercises, progress and reports.

Closed by default, token-only identity, no solutions before solved, reports
for players and arbiter only. Exercises and reports are written directly to
the store : no Stockfish engine needed.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from palamede_chessboard import mcp_chessboard_server
from palamede_chessboard.chessboard_state import GameMetadata, GameState, TimeControl
from palamede_chessboard.coach import play
from palamede_chessboard.coach.store import (
    add_exercises,
    player_path,
    read_exercises,
    write_report,
)
from palamede_chessboard.mcp_chessboard_server import call_tool
from palamede_chessboard.players import registry
from palamede_chessboard.players import tokens as token_format
from palamede_chessboard.viewer.app import build_app
from tests.mcp.conftest import _decode

HUMAN, OTHER, AGENT = "human-player", "other-player", "agent-player"
#: 1.e4 Nf6 2.e5, black to move : the knight is attacked by the pawn.
BEFORE = "rnbqkb1r/pppppppp/5n2/4P3/8/8/PPPP1PPP/RNBQKBNR b KQkq - 0 2"


def _exercise(kind: str, **solution) -> dict:
    return {
        "id": f"{kind}-1",
        "kind": kind,
        "source_game_id": "g1",
        "ply": 4,
        "fen": BEFORE,
        "side": "black",
        "motif": "ignored_threat",
        **solution,
        "state": "proposed",
        "attempts": [],
        "game_ids": [],
        "created_at": "2026-11-04T19:00:00+00:00",
    }


FIND = _exercise(
    "find_move",
    solution_uci="f6d5",
    solution_san="Nd5",
    gap_cp=250,
    slower_mates=["f6g4"],
)
ATTACKED = _exercise("attacked", solution_squares=["f6"])


@pytest.fixture
def tokens(games_dir: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    monkeypatch.delenv(registry.REGISTRY_ENV, raising=False)
    issued = {}
    for pid, kind in ((HUMAN, "human"), (OTHER, "human"), (AGENT, "agent")):
        registry.add_player(games_dir, pid, kind=kind)
        issued[pid] = registry.issue_token(games_dir, pid, label="tests")
    add_exercises(games_dir, HUMAN, [dict(FIND), dict(ATTACKED)])
    return issued


@pytest.fixture
def as_token(monkeypatch: pytest.MonkeyPatch):
    def use(value: str | None, *, stdio: bool = False) -> None:
        if stdio:
            monkeypatch.setattr(mcp_chessboard_server, "_request_headers", lambda: None)
            return
        headers = {"authorization": f"Bearer {value}"} if value else {}
        monkeypatch.setattr(mcp_chessboard_server, "_request_headers", lambda: headers)

    return use


@pytest.fixture
def http_client(games_dir: Path) -> TestClient:
    return TestClient(build_app())


@pytest.fixture
def reported(games_dir: Path, tokens: dict[str, str]) -> str:
    GameState.create(
        GameMetadata(
            game_id="g1",
            white="A Grandmaster",
            black="Human-Player",
            arbiter="Agent-Player",
            time_control=TimeControl(format="unrated"),
        ),
        games_dir=games_dir,
    )
    write_report(games_dir, "g1", {"game_id": "g1", "sides": {}})
    return "g1"


async def _call(name: str, arguments: dict | None = None) -> dict:
    return _decode(await call_tool(name, arguments or {}))


def _auth(token: str | None) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"} if token else {}


def _stored(games_dir: Path, exercise_id: str) -> dict:
    return next(e for e in read_exercises(games_dir, HUMAN) if e["id"] == exercise_id)


# --- authentication & registry errors -----------------------------------------

ALL_TOOLS = [
    ("chess_coach_exercises", {}),
    ("chess_coach_start", {"exercise_id": "find_move-1"}),
    ("chess_coach_answer", {"exercise_id": "attacked-1", "squares": ["f6"]}),
    ("chess_coach_progress", {}),
    ("chess_coach_report", {"game_id": "g1"}),
]


@pytest.mark.parametrize(("tool", "arguments"), ALL_TOOLS)
@pytest.mark.parametrize("token", [None, "plm_inconnu"])
async def test_all_coach_tools_refuse_missing_or_unknown_token(
    tokens: dict[str, str], as_token, tool: str, arguments: dict, token: str | None
) -> None:
    as_token(token)
    got = await _call(tool, arguments)
    assert got["status"] == "error"
    assert got["code"] == "UNAUTHENTICATED"
    assert "Jeton" in got["reason"]


@pytest.mark.parametrize(("tool", "arguments"), ALL_TOOLS)
async def test_all_coach_tools_refuse_stdio_and_revoked_token(
    games_dir: Path, tokens: dict[str, str], as_token, tool: str, arguments: dict
) -> None:
    as_token(None, stdio=True)
    assert (await _call(tool, arguments))["code"] == "UNAUTHENTICATED"

    token_id, _ = token_format.parse_token(tokens[OTHER])
    registry.revoke_token(games_dir, OTHER, token_id)
    as_token(tokens[OTHER])
    assert (await _call(tool, arguments))["code"] == "UNAUTHENTICATED"


@pytest.mark.parametrize(("tool", "arguments"), ALL_TOOLS)
async def test_all_coach_tools_report_unreadable_registry(
    games_dir: Path, tokens: dict[str, str], as_token, tool: str, arguments: dict
) -> None:
    registry.registry_path(games_dir).write_text("{", encoding="utf-8")
    as_token(tokens[HUMAN])
    got = await _call(tool, arguments)
    assert got == {
        "status": "error",
        "code": "REGISTRY_UNREADABLE",
        "reason": "Registre des joueurs illisible",
    }


# --- chess_coach_exercises ----------------------------------------------------


async def test_exercises_lists_only_token_player_without_solutions(
    tokens: dict[str, str], as_token, http_client: TestClient
) -> None:
    as_token(tokens[HUMAN])
    got = await _call("chess_coach_exercises")
    http = http_client.get("/api/coach/exercises", headers=_auth(tokens[HUMAN])).json()
    assert got == {"status": "ok", **http}
    assert got["player"] == HUMAN
    assert [e["id"] for e in got["exercises"]] == ["find_move-1", "attacked-1"]
    text = json.dumps(got)
    for field in play.SOLUTION_FIELDS:
        assert field not in text
    assert "f6d5" not in text and "Nd5" not in text

    as_token(tokens[OTHER])
    other = await _call("chess_coach_exercises")
    assert other == {"status": "ok", "player": OTHER, "exercises": []}


async def test_exercises_filters_by_state_and_refuses_unknown(
    tokens: dict[str, str], as_token, http_client: TestClient
) -> None:
    as_token(tokens[HUMAN])
    solved = await _call("chess_coach_exercises", {"state": "solved"})
    assert solved == {"status": "ok", "player": HUMAN, "exercises": []}
    proposed = await _call("chess_coach_exercises", {"state": "proposed"})
    assert len(proposed["exercises"]) == 2

    bad = await _call("chess_coach_exercises", {"state": "done"})
    http_bad = http_client.get("/api/coach/exercises?state=done", headers=_auth(tokens[HUMAN]))
    assert bad["status"] == "error" and bad["code"] == "INVALID_STATE"
    assert bad["reason"] == http_bad.json()["detail"]


async def test_exercises_unreadable_store_leaks_no_path(
    games_dir: Path, tokens: dict[str, str], as_token
) -> None:
    player_path(games_dir, HUMAN).write_text("{", encoding="utf-8")
    as_token(tokens[HUMAN])
    got = await _call("chess_coach_exercises")
    assert got == {
        "status": "error",
        "code": "COACH_STORE_UNREADABLE",
        "reason": play.STORE_UNREADABLE,
    }
    assert str(games_dir) not in got["reason"]


# --- chess_coach_start --------------------------------------------------------


async def test_start_opens_unrated_exercise_and_is_idempotent_while_untouched(
    games_dir: Path, tokens: dict[str, str], as_token
) -> None:
    as_token(tokens[HUMAN])
    first = await _call("chess_coach_start", {"exercise_id": "find_move-1"})
    assert first["status"] == "ok"
    game_id = first["game_id"]
    assert game_id.startswith(f"exo.{HUMAN}.")
    assert "solution_uci" not in first["exercise"]
    state = GameState.load(game_id, games_dir=games_dir)
    assert state.board.fen() == BEFORE
    assert (state.metadata.white, state.metadata.black) == (play.OPPONENT, HUMAN)
    assert state.metadata.rated is False and state.metadata.result == "*"

    second = await _call("chess_coach_start", {"exercise_id": "find_move-1"})
    assert second == first


async def test_start_refuses_unknown_or_other_player_exercise(
    tokens: dict[str, str], as_token, http_client: TestClient
) -> None:
    as_token(tokens[OTHER])
    other = await _call("chess_coach_start", {"exercise_id": "find_move-1"})
    http_other = http_client.post(
        "/api/coach/exercises/find_move-1/start", headers=_auth(tokens[OTHER])
    )
    assert other["code"] == "EXERCISE_NOT_FOUND"
    assert other["reason"] == http_other.json()["detail"]

    as_token(tokens[HUMAN])
    unknown = await _call("chess_coach_start", {"exercise_id": "nope"})
    assert unknown["code"] == "EXERCISE_NOT_FOUND"


async def test_start_refuses_when_live_game_reaches_position(
    games_dir: Path, tokens: dict[str, str], as_token
) -> None:
    live = GameState.create(
        GameMetadata(game_id="live-1", white=HUMAN, black=OTHER),
        games_dir=games_dir,
    )
    for san in ("e4", "Nf6", "e5"):
        live.play_move(san)
    as_token(tokens[HUMAN])
    got = await _call("chess_coach_start", {"exercise_id": "find_move-1"})
    assert got == {
        "status": "error",
        "code": "EXERCISE_CONFLICT",
        "reason": play.POSITION_IN_PLAY,
    }


async def test_start_unreadable_store_is_error(
    games_dir: Path, tokens: dict[str, str], as_token
) -> None:
    player_path(games_dir, HUMAN).write_text("{", encoding="utf-8")
    as_token(tokens[HUMAN])
    got = await _call("chess_coach_start", {"exercise_id": "find_move-1"})
    assert got["code"] == "COACH_STORE_UNREADABLE"
    assert got["reason"] == play.STORE_UNREADABLE


# --- chess_coach_answer -------------------------------------------------------


async def test_answer_clean_solve_reveals_solution(
    games_dir: Path, tokens: dict[str, str], as_token
) -> None:
    as_token(tokens[HUMAN])
    started = await _call("chess_coach_start", {"exercise_id": "attacked-1"})
    assert started["status"] == "ok"
    answered = await _call("chess_coach_answer", {"exercise_id": "attacked-1", "squares": [" F6 "]})
    assert answered["status"] == "ok"
    assert answered["exercise"]["state"] == "solved"
    assert answered["exercise"]["solution_squares"] == ["f6"]
    meta = GameState.load(started["game_id"], games_dir=games_dir).metadata
    assert meta.result == "0-1" and meta.termination_note == play.SOLVED_NOTE


async def test_answer_wrong_then_right_keeps_solution_hidden(
    games_dir: Path, tokens: dict[str, str], as_token
) -> None:
    as_token(tokens[HUMAN])
    started = await _call("chess_coach_start", {"exercise_id": "attacked-1"})
    wrong = await _call(
        "chess_coach_answer", {"exercise_id": "attacked-1", "squares": ["f6", "e7"]}
    )
    assert wrong == {
        "status": "error",
        "code": "EXERCISE_CONFLICT",
        "reason": "Ce ne sont pas les bonnes cases",
    }
    assert GameState.load(started["game_id"], games_dir=games_dir).metadata.result == "*"

    right = await _call("chess_coach_answer", {"exercise_id": "attacked-1", "squares": ["f6"]})
    assert right["status"] == "ok"
    assert right["exercise"]["state"] == "failed"
    assert "solution_squares" not in right["exercise"]
    assert _stored(games_dir, "attacked-1")["state"] == "failed"


async def test_answer_validation_and_conflicts(
    tokens: dict[str, str], as_token, http_client: TestClient
) -> None:
    as_token(tokens[HUMAN])
    not_started = await _call(
        "chess_coach_answer", {"exercise_id": "attacked-1", "squares": ["f6"]}
    )
    http_ns = http_client.post(
        "/api/coach/exercises/attacked-1/answer",
        json={"squares": ["f6"]},
        headers=_auth(tokens[HUMAN]),
    )
    assert not_started["code"] == "EXERCISE_CONFLICT"
    assert not_started["reason"] == http_ns.json()["detail"]

    await _call("chess_coach_start", {"exercise_id": "attacked-1"})
    bad_sq = await _call("chess_coach_answer", {"exercise_id": "attacked-1", "squares": ["z9"]})
    assert bad_sq == {
        "status": "error",
        "code": "INVALID_SQUARES",
        "reason": "Une case s'écrit de a1 à h8",
    }

    too_many = await _call(
        "chess_coach_answer", {"exercise_id": "attacked-1", "squares": ["a1"] * 17}
    )
    assert too_many["code"] == "INVALID_SQUARES"

    bad_type = await _call("chess_coach_answer", {"exercise_id": "attacked-1", "squares": "f6"})
    assert bad_type["code"] == "INVALID_SQUARES"

    wrong_kind = await _call(
        "chess_coach_answer", {"exercise_id": "find_move-1", "squares": ["f6"]}
    )
    assert wrong_kind["code"] == "EXERCISE_CONFLICT"

    as_token(tokens[OTHER])
    other = await _call("chess_coach_answer", {"exercise_id": "attacked-1", "squares": ["f6"]})
    assert other["code"] == "EXERCISE_NOT_FOUND"


# --- chess_coach_progress -----------------------------------------------------


async def test_progress_matches_http_without_solutions_or_fen(
    games_dir: Path, tokens: dict[str, str], as_token, http_client: TestClient
) -> None:
    write_report(
        games_dir,
        "duel",
        {
            "game_id": "duel",
            "game_date": "2026-11-05",
            "game_date_source": "header",
            "sides": {
                "white": {"player": HUMAN, "plies": 20, "by_motif": {"hanging_piece": 1}},
                "black": {"player": OTHER, "plies": 20, "by_motif": {"missed_mate": 3}},
            },
        },
    )
    as_token(tokens[HUMAN])
    got = await _call("chess_coach_progress")
    http = http_client.get("/api/coach/progress", headers=_auth(tokens[HUMAN])).json()
    assert got == {"status": "ok", **http}
    assert got["player"] == HUMAN
    assert got["suggestion"] == {
        "id": "find_move-1",
        "motif": "ignored_threat",
        "kind": "find_move",
    }
    text = json.dumps(got)
    for field in play.SOLUTION_FIELDS:
        assert field not in text
    assert "f6d5" not in text and BEFORE not in text

    as_token(tokens[OTHER])
    other = await _call("chess_coach_progress")
    assert other["player"] == OTHER and other["exercises"] == {} and other["suggestion"] is None
    assert other["games"]["recent"]["motifs"]["missed_mate"]["mistakes"] == 3


async def test_progress_unreadable_store_is_error(
    games_dir: Path, tokens: dict[str, str], as_token
) -> None:
    player_path(games_dir, HUMAN).write_text("{", encoding="utf-8")
    as_token(tokens[HUMAN])
    got = await _call("chess_coach_progress")
    assert got == {
        "status": "error",
        "code": "COACH_STORE_UNREADABLE",
        "reason": play.STORE_UNREADABLE,
    }


# --- chess_coach_report -------------------------------------------------------


async def test_report_for_players_and_arbiter_only(
    tokens: dict[str, str], as_token, reported: str, http_client: TestClient
) -> None:
    as_token(tokens[HUMAN])
    human = await _call("chess_coach_report", {"game_id": reported})
    http = http_client.get(f"/api/coach/reports/{reported}", headers=_auth(tokens[HUMAN])).json()
    assert human == {**http, "status": "ok"}

    as_token(tokens[AGENT])
    arbiter = await _call("chess_coach_report", {"game_id": reported})
    assert arbiter == {"game_id": "g1", "sides": {}, "status": "ok"}

    as_token(tokens[OTHER])
    other = await _call("chess_coach_report", {"game_id": reported})
    http_other = http_client.get(f"/api/coach/reports/{reported}", headers=_auth(tokens[OTHER]))
    assert other["status"] == "error" and other["code"] == "FORBIDDEN"
    assert other["reason"] == http_other.json()["detail"] == play.REPORT_FORBIDDEN


async def test_report_non_account_arbiter_gets_no_access(
    games_dir: Path, tokens: dict[str, str], as_token
) -> None:
    GameState.create(
        GameMetadata(
            game_id="g2",
            white="Somebody Else",
            black="A Grandmaster",
            arbiter="other player",
        ),
        games_dir=games_dir,
    )
    write_report(games_dir, "g2", {"game_id": "g2"})
    as_token(tokens[OTHER])
    got = await _call("chess_coach_report", {"game_id": "g2"})
    assert got["code"] == "FORBIDDEN"


async def test_report_missing_unknown_or_malformed_game(
    games_dir: Path, tokens: dict[str, str], as_token, http_client: TestClient
) -> None:
    as_token(tokens[HUMAN])
    unknown = await _call("chess_coach_report", {"game_id": "nope"})
    assert unknown["code"] == "GAME_NOT_FOUND"
    assert str(games_dir) not in unknown["reason"]

    GameState.create(GameMetadata(game_id="g3", white=HUMAN, black=AGENT), games_dir=games_dir)
    missing = await _call("chess_coach_report", {"game_id": "g3"})
    http_missing = http_client.get("/api/coach/reports/g3", headers=_auth(tokens[HUMAN]))
    assert missing["code"] == "REPORT_NOT_FOUND"
    assert missing["reason"] == http_missing.json()["detail"] == play.REPORT_NOT_FOUND

    bad_id = await _call("chess_coach_report", {"game_id": ".hidden"})
    assert bad_id["code"] == "CHESSBOARD_ERROR"
    assert str(games_dir) not in bad_id["reason"]
