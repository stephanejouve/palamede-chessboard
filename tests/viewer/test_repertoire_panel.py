"""« Mon répertoire » in the viewer (#373, step 3c) : import, queue, review on
the board, the server judging every move.

Tested as text, like the rest of the viewer ; the behaviour is proven end to
end in a browser (see the PR)."""

from __future__ import annotations

import re

from fastapi.testclient import TestClient

from palamede_chessboard.viewer.models import TEMPLATES_DIR
from tests.viewer.conftest import _page_and_scripts


def _js(name: str) -> str:
    return (TEMPLATES_DIR / "viewer" / name).read_text(encoding="utf-8")


REP_JS = _js("_repertoire.js.jinja") + _js("_review.js.jinja")


def _body(source: str, name: str) -> str:
    start = source.index(f"function {name}(")
    end = source.index("\n}\n", start)
    return source[start:end]


def test_the_panel_and_the_band_are_on_the_page_hidden(client: TestClient) -> None:
    page = _page_and_scripts(client)
    assert (
        '<details class="imports" id="repertoire" hidden><summary>Mon répertoire</summary>' in page
    )
    assert '<div class="drill-band" id="review-band" hidden></div>' in page
    for marker in ('id="repertoire-input"', 'id="repertoire-file"', 'id="repertoire-color"'):
        assert marker in page
    assert "function startReview(color, chapter = null)" in page  # the module is served


def test_only_the_repertoire_routes_with_the_session_cookie() -> None:
    assert set(re.findall(r"'(/api/[^']*)'", REP_JS)) == {
        "/api/me/repertoire",
        "/api/me/repertoire/",
    }
    assert "'/review/step'" in _body(REP_JS, "reviewStep")
    assert "Authorization" not in REP_JS and "setInterval" not in REP_JS


def test_replacing_or_deleting_names_the_version_read() -> None:
    assert "'If-Match': '\"' + current.version + '\"'" in _body(REP_JS, "importRepertoire")
    assert "'If-Match': '\"' + current.version + '\"'" in _body(REP_JS, "deleteRepertoire")
    assert "window.confirm(" in _body(REP_JS, "importRepertoire")


def test_the_move_is_the_server_s_to_judge() -> None:
    step = _body(REP_JS, "reviewStep")
    assert "{ moves, move: uci, chapter: r.chapter }" in step
    # Nothing is decided in the page : the verdict and the next moves come back.
    assert "s.judged" in step and "reviewPush(s.played)" in step and "reviewPush(s.reply)" in step


def test_only_the_player_s_side_plays_and_only_at_the_line_s_end() -> None:
    playable = _body(REP_JS, "reviewPlayable")
    assert "idx !== POS.length - 1" in playable
    assert "fenTurn(POS[idx].fen) === REVIEW.color[0]" in playable


def test_the_board_and_the_drop_hook_know_the_review() -> None:
    render = _js("_render.js.jinja")
    assert "gameId() || IMPORT_ID || REVIEW" in _body(render, "draw")
    assert "REVIEW ? reviewPlayable() && REVIEW.color" in _body(render, "draw")
    assert "if (DRILL || REVIEW) return;" in _body(render, "list")
    drill = _js("_drill.js.jinja")
    assert "if (reviewDrop(uci)) return true;" in drill
    # Declared with the state : read by draw() before the module runs.
    assert "let REVIEW = null;" in _js("_state.js.jinja")
    assert "let REVIEW" not in REP_JS


def test_a_promotion_in_the_line_is_sent_back_whole() -> None:
    # Review #392 : the piece was dropped, the next step sent « a7a8 » and the
    # server refused it, the review stuck on « Coup refusé ».
    assert "promo: move.uci.slice(4)" in _body(REP_JS, "reviewPush")
    assert "p.from + p.to + (p.promo || '')" in _body(REP_JS, "reviewMoves")


def test_another_game_or_an_import_leaves_the_review() -> None:
    assert "leaveReview();" in _body(_js("_games_list.js.jinja"), "selectGame")
    assert "leaveReview();" in _body(_js("_imports.js.jinja"), "showImport")


def test_the_import_note_says_what_became_of_the_chapters() -> None:
    note = _body(REP_JS, "repImportedNote")
    for key in ("i.chapters", "i.empty", "i.duplicates"):
        assert key in note


def test_adding_is_the_default_and_names_the_version_read() -> None:
    # Step 3d : the repertoire built file after file ; « Remplacer » only when chosen.
    add = _body(REP_JS, "addToRepertoire")
    assert "repPath(color) + '/merge'" in add
    assert "'If-Match': '\"' + current.version + '\"'" in add
    assert "ev.submitter.dataset.mode === 'replace'" in REP_JS
    assert "(replace ? importRepertoire : addToRepertoire)" in REP_JS


def test_several_files_are_sent_together(client: TestClient) -> None:
    page = _page_and_scripts(client)
    assert 'id="repertoire-file" accept=".pgn,application/x-chess-pgn,text/plain" multiple' in page
    assert 'data-mode="merge">Ajouter au répertoire</button>' in page
    assert 'data-mode="replace">Remplacer</button>' in page
    assert "files.map(f => f.text())" in _body(REP_JS, "repPgnText")


def test_a_miss_is_shown_then_taken_back_and_played_again() -> None:
    # #399 (owner, 25/12) : the line no longer goes on with the planned move ;
    # the player plays again, like Chessconnect's rule for a puzzle (#396).
    step = _body(REP_JS, "reviewStep")
    assert (
        "if (!s.judged.right) { await reviewShowMiss(r, s.judged, settle, true); return; }" in step
    )
    assert step.index("reviewShowMiss") < step.index("reviewPush(s.played)")
    miss = _body(REP_JS, "reviewShowMiss")
    assert "reviewPush(judged.tried)" in miss
    assert "setTimeout(done, REVIEW_MISS_MS)" in miss
    assert miss.index("REVIEW_MISS_MS") < miss.index("POS.pop()")
    assert "if (REVIEW !== r) return;" in miss  # stopped meanwhile : nothing touched
    assert "const REVIEW_MISS_MS = 500;" in REP_JS


def test_the_right_move_played_again_does_not_count() -> None:
    step = _body(REP_JS, "reviewStep")
    assert "r.retrying === 'miss' ? REVIEW_RETRIED : REVIEW_BACK_IN_CHAPTER" in step
    assert "else { r.right += 1;" in step
    shown = _body(REP_JS, "reviewShowMiss")
    assert (
        "if (missed) { r.wrong += 1;" in shown and "r.retrying = missed ? 'miss' : 'off';" in shown
    )
