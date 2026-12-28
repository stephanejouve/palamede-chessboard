"""The repertoire's reading mode in the viewer (#407, PR 1).

Tested as text, like the rest of the viewer ; the behaviour is proven end to
end in a browser (see the PR)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from palamede_chessboard.viewer.models import TEMPLATES_DIR


def _js(name: str) -> str:
    return (TEMPLATES_DIR / "viewer" / name).read_text(encoding="utf-8")


def _body(source: str, name: str) -> str:
    start = source.index(f"function {name}(")
    end = source.index("\n}\n", start)
    return source[start:end]


READ = _js("_rep_read.js.jinja")
RENDER = _js("_render.js.jinja")
REP = _js("_repertoire.js.jinja") + _js("_review.js.jinja")


def test_the_page_holds_the_band_and_each_colour_a_read_button(client: TestClient) -> None:
    assert '<div class="drill-band" id="read-band" hidden></div>' in client.get("/").text
    assert 'data-rep="read">Lire</button>' in _body(REP, "repItem")
    assert "else if (button.dataset.rep === 'read') startRead(item.dataset.color);" in REP


def test_the_tree_is_read_from_the_server_for_the_session_s_player() -> None:
    start = _body(READ, "startRead")
    assert "repFetch('GET', repPath(color) + '/tree')" in start
    assert (
        "if (!got.ok) { repSay('Lecture impossible : ' + got.detail + '.', true); return; }"
        in start
    )
    # The game shown is left, as for a review : no stream, no clock.
    assert (
        "CURRENT_GAME = ''" in start
        and "startEventStream();" in start
        and "leaveReview();" in start
    )


def test_the_line_runs_through_the_path_then_on_along_the_main_line() -> None:
    line = _body(READ, "readLine")
    assert "const k = depth < path.length ? path[depth] : 0;" in line
    assert "san: node.san + node.glyph" in line
    assert "shapes: node.shapes, comment: node.comment, avoid: node.avoid, node, k" in line
    follow = _body(READ, "readFollow")
    assert "readPath().concat([k])" in follow and "idx = path.length;" in follow


def test_the_band_shows_the_comment_the_counter_example_and_the_branches() -> None:
    html = _body(READ, "readHtml")
    assert "escapeHtml(here.comment)" in html
    assert "Contre-exemple : ce coup est à éviter, la révision ne le demande jamais." in html
    options = _body(READ, "readOptions")
    assert "if (node.children.length < 2) return '';" in options
    assert 'data-read="follow" data-k="' in options and "escapeHtml(c.san + c.glyph)" in options


def test_the_board_is_shown_unplayable_with_its_arrows() -> None:
    draw = _body(RENDER, "draw")
    assert "gameId() || IMPORT_ID || REVIEW || REP_READ" in draw
    assert "const atLive = idx === POS.length - 1 && !IMPORT_ID && !REP_READ;" in draw
    # Shapes are hidden only while a move is asked : reading shows them.
    shapes = _body(RENDER, "boardShapes")
    assert "if (DRILL) return [];" in shapes
    assert "if (REVIEW) return reviewPlayable() ? [] : (POS[idx].shapes || []);" in shapes
    assert "if (REP_READ) renderRead();" in _body(RENDER, "upd")


def test_reading_gives_way_to_any_other_view() -> None:
    assert "leaveRead();" in _body(REP, "startReview")
    assert "leaveRead();" in _body(_js("_imports.js.jinja"), "showImport")
    assert "leaveRead();" in _body(_js("_games_list.js.jinja"), "selectGame")
    assert "(REVIEW || REP_READ)" in REP  # signed out : left
