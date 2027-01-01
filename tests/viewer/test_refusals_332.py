"""One operation, the same refusals, by MCP and by HTTP (#332, point 3).

S12 (cases 6 to 8) : the viewer's HTTP API refused in French (#326, #327),
the MCP tools in English, from the domain's exception text. The domain now
raises the viewer's texts (:mod:`palamede_chessboard.refusals`) and the MCP
``reason`` is the HTTP ``detail``, word for word ; the ``code`` is unchanged.
"""

from __future__ import annotations

from pathlib import Path

import chess
import pytest
from fastapi.testclient import TestClient

from palamede_chessboard import chess_arbiter, refusals
from palamede_chessboard.chessboard_state import GameMetadata, GameState, TimeControl
from palamede_chessboard.mcp_chessboard_server import call_tool
from palamede_chessboard.players import registry
from palamede_chessboard.viewer import refusals as viewer_refusals
from tests.mcp.conftest import _decode

GAME = "agents-332"
#: The MCP verb → the HTTP route (``/draw/accept`` for ``agree_draw``).
_HTTP_VERB = {"offer": "offer", "agree": "accept", "decline": "decline"}


@pytest.fixture
def tokens(games_dir: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    monkeypatch.delenv(registry.REGISTRY_ENV, raising=False)
    issued = {}
    for pid, kind in (("stephane", "human"), ("bot-maia-1100", "agent"), ("patrice", "human")):
        registry.add_player(games_dir, pid, kind=kind)
        issued[pid] = registry.issue_token(games_dir, pid, label="tests")
    return issued


def _game(games_dir: Path, *, result: str = "*", offer_by: str | None = None) -> GameState:
    """An agents' game without clock : stephane (white) vs bot-maia-1100, 1.e4 played."""
    state = GameState.create(
        GameMetadata(
            game_id=GAME,
            white="stephane",
            black="bot-maia-1100",
            time_control=TimeControl(format="unrated"),
        ),
        games_dir=games_dir,
    )
    state.play_move("e4")
    if offer_by is not None:
        state.offer_draw(by=offer_by)
    if result != "*":
        state.metadata.result, state.metadata.termination = result, "normal"
        state.save()
    return state


def _http(client: TestClient, token: str, path: str, **payload):
    return client.post(
        f"/api/games/{GAME}/{path}",
        json=payload or None,
        headers={"Authorization": f"Bearer {token}"},
    )


async def _mcp(tool: str, **arguments):
    return _decode(await call_tool(tool, {"game_id": GAME, **arguments}))


# --- the viewer's texts and the domain's are the same strings ---------------------------------


def test_the_domain_and_the_viewer_carry_the_same_texts() -> None:
    """Until ``viewer/refusals.py`` imports from the domain (Leader's lot), two copies, kept equal."""
    assert refusals.GAME_OVER == viewer_refusals.GAME_OVER
    assert refusals.UNREADABLE == viewer_refusals.UNREADABLE
    assert refusals.NO_MOVE == viewer_refusals.NO_MOVE
    assert refusals.french_san("Rf1 exd8=Q+ O-O") == viewer_refusals.french_san("Rf1 exd8=Q+ O-O")
    assert refusals.not_possible("Tf1") == viewer_refusals.not_possible("Tf1")
    assert refusals.not_possible("aucune pièce en h1") == viewer_refusals.not_possible(
        "aucune pièce en h1"
    )


@pytest.mark.parametrize(
    ("text", "action", "offer", "side"),
    [
        (refusals.END_GAME_OVER, "resign", None, "white"),
        (refusals.END_OPPONENT_OFFERED, "offer", {"by": "black", "ply": 1}, "white"),
        (refusals.END_NO_OFFER, "agree", None, "white"),
        (refusals.END_OWN_OFFER, "agree", {"by": "white", "ply": 1}, "white"),
    ],
)
def test_the_end_texts_are_those_of_the_viewer(
    text: str, action: str, offer: dict | None, side: str
) -> None:
    import chess

    board = chess.Board()
    result = "1-0" if text == refusals.END_GAME_OVER else "*"
    assert text == viewer_refusals.end_refused(action, board, result, offer, side)


def test_the_identity_texts_are_those_of_the_viewer() -> None:
    from palamede_chessboard.viewer.routers import games

    assert refusals.MOVE_REFUSALS == games._MOVE_REFUSALS


# --- MCP reason == HTTP detail, case by case ----------------------------------------------------


@pytest.mark.asyncio
async def test_a_move_on_a_game_over_is_refused_the_same_way(
    client: TestClient, tokens: dict, games_dir: Path
) -> None:
    _game(games_dir, result="1-0")
    by_http = _http(client, tokens["bot-maia-1100"], "move", san="Nc6")
    by_mcp = await _mcp("chess_play_move", move_san="Nc6")
    assert by_http.status_code == 409
    assert (by_mcp["status"], by_mcp["code"]) == ("error", "INVALID_STATE")
    assert by_mcp["reason"] == by_http.json()["detail"] == "Coup refusé : la partie est terminée."
    assert GameState.load(GAME, games_dir=games_dir).san_history == ["e4"]


@pytest.mark.asyncio
async def test_an_illegal_move_is_refused_the_same_way_in_french_notation(
    client: TestClient, tokens: dict, games_dir: Path
) -> None:
    _game(games_dir)
    by_http = _http(client, tokens["bot-maia-1100"], "move", san="Rf1")
    by_mcp = await _mcp("chess_play_move", move_san="Rf1")
    assert by_http.status_code == 422
    assert (by_mcp["status"], by_mcp["code"]) == ("error", "ILLEGAL_MOVE")
    assert (
        by_mcp["reason"]
        == by_http.json()["detail"]
        == "Coup refusé : Tf1 n'est pas possible dans cette position."
    )
    # The engine-guard's reason stays out of the text (no ply, no English).
    assert "ply" not in by_mcp["reason"] and "rejected" not in by_mcp["reason"]


@pytest.mark.asyncio
async def test_a_move_that_names_no_piece_is_said_the_french_way(games_dir: Path) -> None:
    _game(games_dir)
    body = await _mcp("chess_play_move", move_san="Zz9")
    assert body["code"] == "ILLEGAL_MOVE"
    assert body["reason"] == refusals.not_possible("Zz9")


@pytest.mark.asyncio
@pytest.mark.parametrize("action", ["resign", "offer_draw", "agree_draw", "decline_draw"])
async def test_an_end_action_on_a_game_over_is_refused_the_same_way(
    client: TestClient, tokens: dict, games_dir: Path, action: str
) -> None:
    _game(games_dir, result="1-0")
    path = "resign" if action == "resign" else "draw/" + _HTTP_VERB[action.split("_")[0]]
    by_http = _http(client, tokens["stephane"], path)
    by_mcp = await _mcp(f"chess_{action}", by="white")
    assert by_http.status_code == 409, by_http.json()
    assert (by_mcp["status"], by_mcp["code"]) == ("error", "INVALID_STATE")
    assert by_mcp["reason"] == by_http.json()["detail"] == "La partie est terminée."


@pytest.mark.asyncio
async def test_offering_when_the_opponent_already_did_is_refused_the_same_way(
    client: TestClient, tokens: dict, games_dir: Path
) -> None:
    _game(games_dir, offer_by="black")
    by_http = _http(client, tokens["stephane"], "draw/offer")
    by_mcp = await _mcp("chess_offer_draw", by="white")
    assert by_http.status_code == 409
    assert by_mcp["code"] == "INVALID_STATE"
    assert by_mcp["reason"] == by_http.json()["detail"] == refusals.END_OPPONENT_OFFERED


@pytest.mark.asyncio
@pytest.mark.parametrize("action", ["agree", "decline"])
async def test_answering_no_offer_is_refused_the_same_way(
    client: TestClient, tokens: dict, games_dir: Path, action: str
) -> None:
    _game(games_dir)
    by_http = _http(client, tokens["stephane"], "draw/" + _HTTP_VERB[action])
    by_mcp = await _mcp(f"chess_{action}_draw", by="white")
    assert by_http.status_code == 409
    assert by_mcp["code"] == "INVALID_STATE"
    assert by_mcp["reason"] == by_http.json()["detail"] == refusals.END_NO_OFFER


@pytest.mark.asyncio
@pytest.mark.parametrize("action", ["agree", "decline"])
async def test_answering_ones_own_offer_is_refused_the_same_way(
    client: TestClient, tokens: dict, games_dir: Path, action: str
) -> None:
    _game(games_dir, offer_by="white")
    by_http = _http(client, tokens["stephane"], "draw/" + _HTTP_VERB[action])
    by_mcp = await _mcp(f"chess_{action}_draw", by="white")
    assert by_http.status_code == 409
    assert by_mcp["code"] == "INVALID_STATE"
    assert by_mcp["reason"] == by_http.json()["detail"] == refusals.END_OWN_OFFER


# --- identity refusals of chess_seat : the code, now with the viewer's text --------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("who", "code", "status"),
    [(None, "UNAUTHENTICATED", 401), ("patrice", "NOT_A_PLAYER", 403)],
)
async def test_chess_seat_refuses_with_the_viewers_text(
    client: TestClient,
    tokens: dict,
    games_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    who: str | None,
    code: str,
    status: int,
) -> None:
    from palamede_chessboard import mcp_chessboard_server

    _game(games_dir)
    headers = {"authorization": f"Bearer {tokens[who]}"} if who else {}
    monkeypatch.setattr(mcp_chessboard_server, "_request_headers", lambda: headers)
    by_mcp = await _mcp("chess_seat")
    by_http = client.get(
        f"/api/games/{GAME}/seat",
        headers={"Authorization": f"Bearer {tokens[who]}"} if who else {},
    )
    assert by_http.status_code == status
    assert (by_mcp["status"], by_mcp["code"]) == ("error", code)
    assert by_mcp["reason"] == by_http.json()["detail"]


# --- a legal move written wrong is not « impossible » (review Leader #340, point 9.b) ----------

TWO_KNIGHTS_TO_D2 = "rnbqkbnr/pppppppp/8/8/8/5N2/PPP1PPPP/RNBQKB1R w KQkq - 0 1"
#: Knights on b1 and b3, d2 free : « Nbd2 » is written half way and still ambiguous
#: (reviews Leader 5866169442 and Admin 5866179128 on #340).
KNIGHTS_B1_B3_TO_D2 = "rnbqkbnr/pppppppp/8/8/3P4/1N6/PPP1PPPP/RNBQKB1R w KQkq - 0 1"
_ENGLISH_LETTERS = str.maketrans("RDTFC", "KQRBN")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("moves", "fen", "san", "text"),
    [
        (
            ["e4", "e5", "Nf3", "Nc6"],
            None,
            "Ne5",
            "Coup refusé : Ce5 prend une pièce : écrivez Cxe5.",
        ),
        (["e4", "e5"], None, "Nxf3", "Coup refusé : Cxf3 ne prend rien : écrivez Cf3."),
        (["e4", "f5"], None, "Qh5", "Coup refusé : Dh5 donne échec : écrivez Dh5+."),
        (["e4", "e5"], None, "Qh5+", "Coup refusé : Dh5+ ne donne pas échec : écrivez Dh5."),
        (["f3", "e5", "g4"], None, "Qh4", "Coup refusé : Dh4 est mat : écrivez Dh4#."),
        (["f3", "e5", "g4"], None, "Qh4+", "Coup refusé : Dh4+ est mat : écrivez Dh4#."),
        (["e4", "e5"], None, "Qh5#", "Coup refusé : Dh5# n'est pas mat : écrivez Dh5."),
        (
            [],
            TWO_KNIGHTS_TO_D2,
            "Nd2",
            "Coup refusé : Cd2 est ambigu : précisez la case de départ (Cfd2, Cbd2).",
        ),
        (
            [],
            KNIGHTS_B1_B3_TO_D2,
            "Nbd2",
            "Coup refusé : Cbd2 est ambigu : précisez la case de départ (C3d2, C1d2).",
        ),
        ([], None, "Rf1", "Coup refusé : Tf1 n'est pas possible dans cette position."),
    ],
)
async def test_a_legal_move_written_wrong_says_what_to_write(
    games_dir: Path, moves: list[str], fen: str | None, san: str, text: str
) -> None:
    """The strict arbiter refuses the notation of a legal move : the text says the SAN to write,
    « n'est pas possible » stays for a move that does not exist. Probed by MCP, as an agent does."""
    state = GameState.create(
        GameMetadata(
            game_id=GAME,
            white="stephane",
            black="bot-maia-1100",
            time_control=TimeControl(format="unrated"),
        ),
        games_dir=games_dir,
        starting_fen=fen,
    )
    for move in moves:
        state.play_move(move)
    body = await _mcp("chess_play_move", move_san=san)
    assert (body["status"], body["code"]) == ("error", "ILLEGAL_MOVE")
    assert body["reason"] == text
    assert GameState.load(GAME, games_dir=games_dir).san_history == state.san_history


def test_the_corrected_san_is_then_accepted(games_dir: Path) -> None:
    """What the text says to write is a move the board takes."""
    state = _game(games_dir)  # 1.e4 played, Black to move
    state.play_move("e5")
    state.play_move("Nf3")
    state.play_move("Nc6")
    with pytest.raises(Exception) as caught:
        state.play_move("Ne5")
    fix = str(caught.value).split("écrivez ")[1].rstrip(".")
    assert fix == "Cxe5"
    state.play_move(fix.replace("C", "N"))  # the English SAN of the French text
    assert state.san_history[-1] == "Nxe5"


@pytest.mark.parametrize(
    ("fen", "san"), [(TWO_KNIGHTS_TO_D2, "Nd2"), (KNIGHTS_B1_B3_TO_D2, "Nbd2")]
)
def test_every_candidate_of_an_ambiguous_san_is_then_accepted(fen: str, san: str) -> None:
    """The candidates in the text are moves the strict arbiter takes as written."""
    board = chess.Board(fen)
    strict = chess_arbiter.validate_san_strict(board, san)
    assert (strict.ok, strict.kind) == (False, "ambiguous")
    text = refusals.move_refused(strict.kind, san, strict.suggestion)
    candidates = text[text.index("(") + 1 : text.index(")")].split(", ")
    assert len(candidates) == 2
    for candidate in candidates:
        assert chess_arbiter.validate_san_strict(board, candidate.translate(_ENGLISH_LETTERS)).ok


@pytest.mark.parametrize("kind", sorted(refusals.NOTATION))
def test_a_notation_refusal_without_suggestion_never_says_impossible(kind: str) -> None:
    """The safety net : the move is legal, so the text names the fault and stops there."""
    text = refusals.move_refused(kind, "Nbd2", "")
    assert text.startswith("Coup refusé : Cbd2 ") and text.endswith(".")
    assert "n'est pas possible" not in text and "(" not in text and "écrivez" not in text
    if kind == "ambiguous":
        assert text == "Coup refusé : Cbd2 est ambigu : précisez la case de départ."


# --- the clock : the same refusals by the viewer's click and by chess_clock_start ---------------


@pytest.mark.asyncio
async def test_starting_the_clock_of_a_game_over_is_refused_the_same_way(
    client: TestClient, tokens: dict, games_dir: Path
) -> None:
    """clock_moves raised « La partie est terminée » without its period : the domain's text now."""
    _game(games_dir, result="1-0")
    r = _http(client, tokens["stephane"], "clock/start")
    assert (r.status_code, r.json()["detail"]) == (409, refusals.END_GAME_OVER)
    body = await _mcp("chess_clock_start")
    assert (body["code"], body["reason"]) == ("INVALID_STATE", refusals.END_GAME_OVER)


@pytest.mark.asyncio
async def test_a_game_without_clock_says_so_in_french_on_both_media(
    client: TestClient, tokens: dict, games_dir: Path
) -> None:
    """chess_clock_start answered « Game has no clock (TimeControl=unrated). » : the viewer's text."""
    _game(games_dir)
    r = _http(client, tokens["stephane"], "clock/start")
    assert r.status_code == 409
    body = await _mcp("chess_clock_start")
    assert body["code"] == "NO_CLOCK"
    assert body["reason"] == r.json()["detail"] == "Cette partie n'a pas de pendule"


# --- #332 residual parity : clocked game-over, blank SAN, unknown side --------------------------


@pytest.mark.asyncio
async def test_move_on_clocked_game_over_before_clock_start_matches_http(
    client: TestClient, tokens: dict, games_dir: Path
) -> None:
    """S12 case 7 : a clocked game ended before the clock starts still returns GAME_OVER."""
    from palamede_chessboard.chessboard_clock import init_and_save_clock

    tc = TimeControl(format="5+3")
    state = GameState.create(
        GameMetadata(game_id=GAME, white="stephane", black="bot-maia-1100", time_control=tc),
        games_dir=games_dir,
    )
    init_and_save_clock(GAME, tc, games_dir=games_dir)
    state.resign(by="white")

    by_http_uci = _http(client, tokens["stephane"], "move", uci="e2e4")
    by_http_san = _http(client, tokens["stephane"], "move", san="e4")
    by_mcp = await _mcp("chess_play_move", move_san="e4")

    assert (by_http_uci.status_code, by_http_uci.json()["detail"]) == (409, refusals.GAME_OVER)
    assert (by_http_san.status_code, by_http_san.json()["detail"]) == (409, refusals.GAME_OVER)
    assert (by_mcp["status"], by_mcp["code"], by_mcp["reason"]) == (
        "error",
        "INVALID_STATE",
        refusals.GAME_OVER,
    )


@pytest.mark.asyncio
async def test_stale_ply_keeps_priority_over_game_over_and_unstarted_clock(
    games_dir: Path,
) -> None:
    """expected_ply guard fires before GAME_OVER and CLOCK_NOT_STARTED."""
    from palamede_chessboard.chessboard_clock import init_and_save_clock

    tc = TimeControl(format="5+3")
    state = GameState.create(
        GameMetadata(game_id=GAME, white="stephane", black="bot-maia-1100", time_control=tc),
        games_dir=games_dir,
    )
    init_and_save_clock(GAME, tc, games_dir=games_dir)

    stale_live = await _mcp("chess_play_move", move_san="e4", expected_ply=2)
    assert (stale_live["status"], stale_live["code"]) == ("error", "STALE_PLY")
    assert (stale_live["current_ply"], stale_live["expected_ply"]) == (0, 2)

    state.resign(by="white")
    stale_over = await _mcp("chess_play_move", move_san="e4", expected_ply=2)
    assert (stale_over["status"], stale_over["code"]) == ("error", "STALE_PLY")
    assert (stale_over["current_ply"], stale_over["expected_ply"]) == (0, 2)


@pytest.mark.asyncio
@pytest.mark.parametrize("blank", ["", "   "])
async def test_blank_san_returns_no_move_refusal(games_dir: Path, blank: str) -> None:
    """S12 case 6 : an empty or whitespace-only SAN never renders a broken sentence."""
    _game(games_dir)
    assert refusals.not_possible(blank) == refusals.NO_MOVE
    assert refusals.move_refused("illegal", blank) == refusals.NO_MOVE
    body = await _mcp("chess_play_move", move_san=blank)
    assert (body["status"], body["code"], body["reason"]) == (
        "error",
        "ILLEGAL_MOVE",
        refusals.NO_MOVE,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("action", ["resign", "offer_draw", "agree_draw", "decline_draw"])
async def test_end_action_unknown_side_is_refused_in_french_after_game_over(
    games_dir: Path, action: str
) -> None:
    """S12 case 8 : invalid ``by`` refuses in French (CHESSBOARD_ERROR) ; game over wins first."""
    _game(games_dir)
    live = await _mcp(f"chess_{action}", by="phantom")
    assert (live["status"], live["code"], live["reason"]) == (
        "error",
        "CHESSBOARD_ERROR",
        refusals.END_UNKNOWN_SIDE,
    )
    assert "Cannot resolve" not in live["reason"]

    GameState.load(GAME, games_dir=games_dir).resign(by="white")
    over = await _mcp(f"chess_{action}", by="phantom")
    assert (over["status"], over["code"], over["reason"]) == (
        "error",
        "INVALID_STATE",
        refusals.END_GAME_OVER,
    )
