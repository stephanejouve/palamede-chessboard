"""The layout of step 4 (#147) : board fixed on the left, tabs, drawer.

Tested as text, like the rest of the viewer ; the layout itself is proven
end to end in a browser (see the PR)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from palamede_chessboard.viewer.models import TEMPLATES_DIR


def _js(name: str) -> str:
    return (TEMPLATES_DIR / "viewer" / name).read_text(encoding="utf-8")


def _body(source: str, name: str) -> str:
    start = source.index(f"function {name}(")
    end = source.index("\n}\n", start)
    return source[start:end]


LAYOUT = _js("_layout.js.jinja")
CSS = _js("_styles.css.jinja")
TRAIL = _js("_opening_trail.js.jinja")


def _between(page: str, start: str, end: str) -> str:
    i = page.index(start)
    return page[i : page.index(end, i)]


def test_the_board_column_holds_the_board_the_bands_and_copy_line(client: TestClient) -> None:
    page = client.get("/").text
    board = _between(page, '<div class="board-col">', '<div class="side-col">')
    for marker in (
        'id="board"',
        'id="review-band"',
        'id="read-band"',
        'id="copy-line"',
        'id="flip-btn"',
    ):
        assert marker in board, marker


def test_the_side_column_has_three_tabs_and_their_panels(client: TestClient) -> None:
    page = client.get("/").text
    side = _between(page, '<div class="side-col">', '<aside class="drawer"')
    assert side.count('role="tab"') == 3
    study = _between(side, 'data-panel="study"', "</section>")
    review = _between(side, 'data-panel="review"', "</section>")
    coach = _between(side, 'data-panel="coach"', "</section>")
    assert 'id="moves"' in study and 'id="commentary"' in study and 'id="captures"' in study
    assert 'id="repertoire"' in review and 'id="coach"' in review
    assert 'id="engine"' in coach
    assert 'data-panel="review" hidden' in side and 'data-panel="coach" hidden' in side


def test_the_administration_sits_in_the_drawer(client: TestClient) -> None:
    page = client.get("/").text
    drawer = _between(page, '<aside class="drawer" id="admin-drawer"', "</aside>")
    for marker in (
        'id="imports"',
        'id="repertoire-form"',
        'id="repertoire-note"',
        'id="elo-board"',
    ):
        assert marker in drawer, marker
    assert 'id="repertoire-import" hidden' in drawer  # shown once signed in
    assert 'id="drawer-btn"' in _between(page, '<div class="header"', '<div class="layout">')
    assert 'id="opening-trail"' in _between(page, '<div class="header"', '<div class="layout">')


def test_a_tab_is_remembered_by_the_browser_only_and_storage_may_fail() -> None:
    body = _body(LAYOUT, "showTab")
    assert "try { localStorage.setItem(TAB_KEY, name); } catch (e)" in body
    assert "p.hidden = p.dataset.panel !== name;" in body
    assert "try { saved = localStorage.getItem(TAB_KEY); } catch (e)" in LAYOUT


def test_the_drawer_reads_the_repertoire_and_closes_on_escape() -> None:
    body = _body(LAYOUT, "openDrawer")
    assert "if (signedIn()) loadRepertoire();" in body  # the version a « Remplacer » names
    assert "ev.key === 'Escape' && !drawer.hidden" in LAYOUT
    assert "document.getElementById('repertoire-import').hidden = repBox.hidden;" in _js(
        "_repertoire.js.jinja"
    )


def test_each_mode_opens_its_tab() -> None:
    assert "showTab('review');" in _body(_js("_review.js.jinja"), "startReview")
    read = _js("_rep_read.js.jinja")
    assert (
        "showTab('study');\n  openDrawer(false);"
        in read[read.index("async function startRead(color)") :]
    )
    assert "showTab('study'); openDrawer(false); showImport(id, got.data);" in _js(
        "_imports.js.jinja"
    )
    assert "showTab('study');" in _body(_js("_games_list.js.jinja"), "selectGame")


def test_the_trail_s_chapter_menu_restarts_the_review() -> None:
    body = _body(TRAIL, "chapterPickHtml")
    assert "if (!q || !q.chapters || q.chapters.length < 2) return '';" in body
    assert "escapeHtml(value)" in body and "escapeHtml(label)" in body
    assert "startReview(REVIEW.color, pick.value || null)" in TRAIL


def test_one_screen_no_page_scroll_and_a_board_never_squeezed() -> None:
    assert ".wrap { max-width: 1280px; width: 100%; height: calc(100vh - 48px);" in CSS
    assert "grid-template-columns: minmax(0, 55fr) minmax(0, 45fr)" in CSS
    assert "#board { display: block; height: auto; aspect-ratio: 1 / 1;" in CSS
    assert "flex-shrink: 0; }" in CSS  # a band under the board never squeezes it
    assert ".tab-panel { flex: 1; min-height: 0; overflow-y: auto; }" in CSS
    assert "@media (max-width: 900px)" in CSS
