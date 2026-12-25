"""The « Parties importées » panel of the viewer (#376, step 2).

The page is tested as text, like the rest of the viewer : the panel is
there and hidden until a session, it reads the list when opened only, it
holds no token, it escapes what the server sends, and an import shown on the
board leaves every route of the server's games alone.
"""

from __future__ import annotations

import re

from fastapi.testclient import TestClient

from palamede_chessboard.viewer.models import TEMPLATES_DIR
from tests.viewer.conftest import _page_and_scripts


def _js(name: str) -> str:
    return (TEMPLATES_DIR / "viewer" / name).read_text(encoding="utf-8")


IMPORTS_JS = _js("_imports.js.jinja")


def _body(source: str, name: str) -> str:
    start = source.index(f"function {name}(")
    end = source.index("\n}\n", start)
    return source[start:end]


def test_the_panel_is_on_the_page_hidden_until_a_session(client: TestClient) -> None:
    page = _page_and_scripts(client)
    assert '<details class="imports" id="imports" hidden>' in page
    assert '<form class="imports-form" id="imports-form">' in page
    assert '<textarea id="imports-input"' in page
    assert "importsBox.hidden = !signedIn();" in _body(IMPORTS_JS, "renderImports")


def test_the_list_is_read_when_the_panel_opens_never_polled() -> None:
    assert (
        "importsBox.addEventListener('toggle', () => { if (importsBox.open) loadImports(); });"
        in IMPORTS_JS
    )
    assert "setInterval" not in IMPORTS_JS


def test_no_token_in_the_page_nor_in_a_url() -> None:
    # #351 : the session cookie says who asks ; no Authorization header.
    assert "Authorization" not in IMPORTS_JS and "Bearer" not in IMPORTS_JS
    for url in re.findall(r"'(/api/[^']*)'", IMPORTS_JS):
        assert "token" not in url


def test_only_the_import_routes_are_called() -> None:
    # Never /api/positions, /api/engine, /api/games… for an import : 404 there.
    assert set(re.findall(r"'(/api/[^']*)'", IMPORTS_JS)) == {"/api/me/imports", "/api/me/imports/"}


def test_what_the_server_sends_is_escaped() -> None:
    item = _body(IMPORTS_JS, "importItem")
    for value in (
        "escapeHtml(g.game_id)",
        "escapeHtml((g.white || '?') + ' – ' + (g.black || '?'))",
        "escapeHtml(gselDate(g.date))",
        "escapeHtml(g.result)",
    ):
        assert value in item
    # The note and the errors are text, never HTML.
    assert "importsNote.textContent = text;" in IMPORTS_JS
    assert "importsNote.innerHTML" not in IMPORTS_JS


def test_the_headers_of_any_game_are_escaped() -> None:
    # An imported PGN says what it wants in White or Black (#376).
    headers = _body(_js("_poll.js.jinja"), "renderHeaders")
    for name in ("h.White || '?'", "h.Black || '?'", "h.ECO", "h.Date"):
        assert f"escapeHtml({name})" in headers
    assert "escapeHtml(h.Result + endReason(h.Termination))" in headers


def test_an_import_shown_leaves_the_server_s_routes_alone() -> None:
    show = _body(IMPORTS_JS, "showImport")
    # gameId() empty : the polls, the stream, the seat and the engine stay quiet.
    assert "CURRENT_GAME = '';" in show
    assert "startEventStream();" in show  # closes the previous stream, opens none
    assert "CLOCK = null;" in show
    assert "document.getElementById('engine').innerHTML = IMPORT_ENGINE;" in show
    state = _js("_state.js.jinja")
    assert "let CURRENT_GAME = IMPORT_ID ? '' : (params.get('game') || '').trim();" in state
    for name, guard in (
        ("pollPositions", "if (!game) return;"),
        ("pollClock", "if (!game) return;"),
        ("pollComments", "if (!game) return;"),
        ("pollEngine", "if (!gameId() || POS.length === 0) return;"),
    ):
        assert guard in _body(_js("_poll.js.jinja"), name), name
    assert "if (!gameId() || !window.EventSource) return;" in _js("_live.js.jinja")


def test_an_import_is_read_only_on_the_board() -> None:
    draw = _body(_js("_render.js.jinja"), "draw")
    # The repertoire's reading mode (#407) is shown read only too.
    assert "if (!POS[idx] || !(gameId() || IMPORT_ID || REVIEW || REP_READ)) return;" in draw
    assert "const atLive = idx === POS.length - 1 && !IMPORT_ID && !REP_READ;" in draw


def test_the_url_keeps_the_import_and_a_server_game_leaves_it() -> None:
    assert "if (IMPORT_ID) p.set('import', IMPORT_ID);" in _body(_js("_poll.js.jinja"), "updateUrl")
    select = _body(_js("_games_list.js.jinja"), "selectGame")
    assert select.index("IMPORT_ID = '';") < select.index("CURRENT_GAME = id;")


def test_a_closed_session_takes_the_import_off_the_board() -> None:
    assert "else if (!signedIn() && POS.length) closeImport();" in IMPORTS_JS
    assert "if (signedIn() && !POS.length) openImport(IMPORT_ID);" in IMPORTS_JS


def test_a_link_goes_as_url_anything_else_as_pgn() -> None:
    body = _body(IMPORTS_JS, "importBody")
    assert "return { url: 'https://' + text };" in body  # lichess.org/… without its scheme
    assert "return { url: text };" in body
    assert "return { pgn: text };" in body


def test_only_the_names_of_the_stripped_headers_are_shown() -> None:
    note = _body(IMPORTS_JS, "importedNote")
    assert "stripped.join(', ')" in note and "data.stripped_headers" in note
