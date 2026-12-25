"""The training band of the viewer (#376, step 3) : a passage of an imported
game, the server plays the other side, the player finds their moves.

Tested as text, like the rest of the viewer ; the behaviour is proven end to
end in a browser (see the PR)."""

from __future__ import annotations

import re

from fastapi.testclient import TestClient

from palamede_chessboard.viewer.models import TEMPLATES_DIR
from tests.viewer.conftest import _page_and_scripts


def _js(name: str) -> str:
    return (TEMPLATES_DIR / "viewer" / name).read_text(encoding="utf-8")


DRILL_JS = _js("_drill.js.jinja")


def _body(source: str, name: str) -> str:
    start = source.index(f"function {name}(")
    end = source.index("\n}\n", start)
    return source[start:end]


def test_the_band_is_on_the_page_hidden(client: TestClient) -> None:
    page = _page_and_scripts(client)
    assert '<div class="drill-band" id="drill-band" hidden></div>' in page
    # Only for an imported game with at least one move.
    assert "drillBand.hidden = !IMPORT_ID || POS.length < 2;" in _body(DRILL_JS, "renderDrill")


def test_the_server_judges_through_the_import_route_only() -> None:
    assert set(re.findall(r"'(/api/[^']*)'", DRILL_JS)) == set()
    assert "importsFetch('POST', importPath(IMPORT_ID) + '/drill'," in _body(DRILL_JS, "drillPost")
    assert "Authorization" not in DRILL_JS and "setInterval" not in DRILL_JS


def test_a_drop_in_a_training_never_goes_to_a_game_route() -> None:
    board = _js("_board.js.jinja")
    drop = board[board.index("async function onUserDrop(") :]
    hook = "if (typeof window.drillDrop === 'function' && window.drillDrop(from + to)) return;"
    assert drop.index(hook) < drop.index("const gid = window.gameId();")
    assert "if (drillPlayable()) drillStep(uci);" in DRILL_JS
    assert "else draw();  // not the moment : the piece goes back" in DRILL_JS


def test_only_the_player_s_side_moves_and_only_on_the_position_to_answer() -> None:
    draw = _body(_js("_render.js.jinja"), "draw")
    assert "(DRILL ? drillPlayable() && DRILL.side : atLive)" in draw
    assert "return !!DRILL && !DRILL.done && !DRILL.busy && idx === DRILL.ply;" in _body(
        DRILL_JS, "drillPlayable"
    )
    board = _js("_board.js.jinja")
    assert "(interactive === true ? 'both' : interactive)" in board


def test_a_training_hides_what_comes_next_and_holds_the_board() -> None:
    render = _js("_render.js.jinja")
    assert "const lastShown = DRILL ? idx : POS.length - 1;" in _body(render, "list")
    assert "b.onclick = () => { if (DRILL || REVIEW) return;" in _body(render, "list")
    assert "if (POS.length === 0 || DRILL) return;" in _body(render, "g")


def test_a_wrong_move_counts_and_tells_the_expected_one() -> None:
    step = _body(DRILL_JS, "drillStep")
    assert "d.mistakes += 1;" in step
    assert "'Pas ce coup : la partie a joué ' + r.expected.san" in step


def test_what_is_shown_is_escaped() -> None:
    # The note (with the server's SAN) and the passage's labels.
    assert "escapeHtml(d.note)" in DRILL_JS and "escapeHtml(DRILL_NOTE)" in DRILL_JS
    assert "escapeHtml(drillPly(DRILL_START))" in DRILL_JS
    assert "escapeHtml(drillPly(d.start))" in DRILL_JS


def test_another_game_ends_the_training() -> None:
    assert "resetDrill();" in _body(_js("_games_list.js.jinja"), "selectGame")
    imports_js = _js("_imports.js.jinja")
    assert "resetDrill();" in _body(imports_js, "showImport")
    assert "resetDrill();" in _body(imports_js, "closeImport")


def test_a_stale_answer_is_dropped() -> None:
    # Stopped or restarted while the server answered : that answer is ignored.
    # The first guard also answers the eBoard's move : the exercise stopped (#396).
    assert DRILL_JS.count("if (DRILL !== d) { settle(EXERCISE_STOPPED); return; }") == 1
    assert DRILL_JS.count("if (DRILL !== d) return;") == 1


# ---- mastery (#376, step 3, PR 2) --------------------------------------------


def test_the_end_of_a_passage_says_where_the_series_stands() -> None:
    step = _body(DRILL_JS, "drillStep")
    assert "d.progress = r.progress || null;" in step
    assert "drillVerdict(d) + (d.done ? drillProgressHtml(d.progress) : '')" in DRILL_JS
    for outcome in ("counted", "same_day", "mastered", "reset"):
        assert f"  {outcome}: p => " in DRILL_JS
    # « untracked » says nothing : the server did not count it.
    assert "untracked" not in DRILL_JS
    assert "escapeHtml(say(p) + kept)" in _body(DRILL_JS, "drillProgressHtml")


def test_the_trained_passages_are_listed_and_picked_again() -> None:
    load = _body(DRILL_JS, "loadDrillPassages")
    assert "importsFetch('GET', importPath(id) + '/drills')" in load
    # Another game shown while the server answered : the answer is dropped.
    assert "if (IMPORT_ID !== id) return;" in load
    assert "loadDrillPassages();" in _body(DRILL_JS, "resetDrill")
    assert "loadDrillPassages();" in _body(DRILL_JS, "stopDrill")
    item = _body(DRILL_JS, "drillPassageItem")
    assert "escapeHtml(drillPly(p.start))" in item and "escapeHtml(drillPly(p.end))" in item
    assert 'data-drill="pick"' in item
    pick = _body(DRILL_JS, "pickPassage")
    assert "DRILL_START = p.start; DRILL_END = p.end; DRILL_SIDE = p.side;" in pick
    assert "startDrill();" in pick
