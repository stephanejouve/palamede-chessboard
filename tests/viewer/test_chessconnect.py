"""Chessconnect's Adapter API, version 1, in the viewer (#396).

Tested as text, like the rest of the viewer ; the behaviour is proven end to
end in a browser, the extension mocked by a script that calls the adapter as
it does (see the PR)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from palamede_chessboard.viewer.models import TEMPLATES_DIR


def _js(name: str) -> str:
    return (TEMPLATES_DIR / "viewer" / name).read_text(encoding="utf-8")


def _body(source: str, name: str) -> str:
    start = source.index(f"function {name}(")
    end = source.index("\n}\n", start)
    return source[start:end]


ADAPTER = _js("_chessconnect.js.jinja")
PLAY = _js("_play.js.jinja")
REVIEW = _js("_repertoire.js.jinja") + _js("_review.js.jinja")
DRILL = _js("_drill.js.jinja")
BOARD = _js("_board.js.jinja")


def test_the_page_holds_the_root_and_the_adapter(client: TestClient) -> None:
    page = client.get("/").text
    assert '<div id="chessconnect-root"></div>' in page  # empty, unstyled
    viewer = (TEMPLATES_DIR / "viewer.js.jinja").read_text(encoding="utf-8")
    assert viewer.index('"viewer/_play.js.jinja"') < viewer.index('"viewer/_chessconnect.js.jinja"')
    assert "window.chessconnectAdapter = {\n  version: 1," in ADAPTER


def test_get_state_never_throws_and_move_turns_an_error_into_a_refusal() -> None:
    start = ADAPTER.index("window.chessconnectAdapter = {")
    adapter = ADAPTER[start:]
    assert "try { return adapterState(); } catch (_) { return null; }" in adapter
    assert "adapterMove(uci).catch(() => ({ ok: false, message:" in adapter


def test_a_board_to_play_on_or_null() -> None:
    state = _body(ADAPTER, "adapterState")
    # The exercise first, then the game ; an import read is no board : null.
    assert state.index("if (REVIEW)") < state.index("if (DRILL)") < state.index("if (CURRENT_GAME)")
    assert state.rstrip().endswith("return null;")
    game = _body(ADAPTER, "gameState")
    # A game watched (no seat) : null, never « both » (#396, comment of 25/12).
    assert "if (!colors.length || !POS.length) return null;" in game
    assert "playerColor: colors.length === 2 ? 'both' : colors[0]" in game
    assert "fen: POS[POS.length - 1].fen" in game  # the live position, not the history shown
    assert "gameId: CURRENT_GAME" in game


def test_an_exercise_has_its_own_game_id_kept_while_it_lasts() -> None:
    assert "'review-' + REVIEW.color + '-' + REVIEW.run" in ADAPTER
    assert "'drill-' + IMPORT_ID + '-' + DRILL.run" in ADAPTER
    assert "run: ++EXERCISE_RUN }" in _body(REVIEW, "startReview")
    assert "run: ++EXERCISE_RUN }" in _body(DRILL, "startDrill")
    exercise = _body(ADAPTER, "exerciseState")
    assert "fen: POS[idx].fen" in exercise
    assert "if (finished) state.outcome = missed ? 'failure' : 'success';" in exercise


def test_a_move_is_checked_then_handed_to_the_board_s_operations() -> None:
    move = _body(ADAPTER, "adapterMove")
    assert "UCI_MOVE.test(uci)" in move
    assert move.index("exerciseMove(uci)") < move.index("playGameMove(uci)")
    # No premove : not the player's turn is refused before any request.
    assert "fenTurn(game.fen) !== game.playerColor[0]) return NOT_YOUR_MOVE" in move
    assert "requestAnimationFrame(" not in ADAPTER + PLAY  # works with the tab in the background
    assert "/^[a-h][1-8][a-h][1-8][qrbn]?$/" in ADAPTER


def test_a_game_move_answers_once_played_and_read_again() -> None:
    play = _body(PLAY, "playGameMove")
    assert (
        play.index("if (!r.ok)")
        < play.index("await pollPositions();")
        < play.index("return { ok: true };")
    )
    assert "typeof body.detail === 'string' ? body.detail" in play  # the server's words (#322)
    # The mouse goes through the same verdict.
    drop = _body(BOARD, "onUserDrop")
    assert "const verdict = await window.playGameMove(uci);" in drop
    assert "fetch(" not in drop


def test_an_exercise_move_waits_for_its_verdict() -> None:
    exercise = _body(PLAY, "exerciseMove")
    assert "new Promise(settle => reviewStep(uci, settle))" in exercise
    assert "new Promise(settle => drillStep(uci, settle))" in exercise
    assert exercise.count("Promise.resolve(NOT_YOUR_MOVE)") == 2


def test_a_review_miss_is_accepted_shown_then_taken_back() -> None:
    miss = _body(REVIEW, "reviewShowMiss")
    # Chessconnect's rule for a puzzle : ok once the miss is shown, then the
    # previous position comes back with the same gameId.
    assert miss.index("reviewPush(judged.tried);") < miss.index("settle({ ok: true });")
    assert (
        miss.index("settle({ ok: true });")
        < miss.index("REVIEW_MISS_MS")
        < miss.index("POS.pop();")
    )
    step = _body(REVIEW, "reviewStep")
    assert (
        step.index("reviewPush(s.played);")
        < step.index("settle({ ok: true });")
        < step.index("REVIEW_PAUSE_MS")
    )
    assert "settle({ ok: false, message: r.note });" in step
    assert "settle(EXERCISE_STOPPED)" in step


def test_a_training_answers_with_the_player_s_move_shown() -> None:
    step = _body(DRILL, "drillStep")
    assert "settle({ ok: false, message: d.note });" in step  # a miss : refused, the position stays
    reply = step.index("drillShow(r.reply.ply);")
    assert reply < step.index("settle({ ok: true });", reply) < step.index("DRILL_PAUSE_MS")
    assert "settle(EXERCISE_STOPPED)" in step
