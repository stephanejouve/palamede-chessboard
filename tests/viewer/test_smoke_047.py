"""The owner's smoke of 0.47.0 (28/12) : the « Étude » tab in a review, the
header's chapters, the chapter menus' width, the idle status.

Tested as text, like the rest of the viewer ; proven end to end in a browser
(see the PR)."""

from __future__ import annotations

from palamede_chessboard.viewer.models import TEMPLATES_DIR


def _js(name: str) -> str:
    return (TEMPLATES_DIR / "viewer" / name).read_text(encoding="utf-8")


def _body(source: str, name: str) -> str:
    start = source.index(f"function {name}(")
    end = source.index("\n}\n", start)
    return source[start:end]


RENDER = _js("_render.js.jinja")
REVIEW = _js("_review.js.jinja")
TRAIL = _js("_opening_trail.js.jinja")
CSS = _js("_styles.css.jinja")


def test_the_study_tab_says_a_review_hides_what_is_to_find_and_offers_to_read() -> None:
    body = _body(RENDER, "list")
    assert "if (REVIEW) m.innerHTML = REVIEW_MOVES_NOTE;" in body
    assert body.index("if (REP_READ)") < body.index("if (REVIEW) m.innerHTML")
    assert "seuls les coups déjà trouvés sont montrés" in REVIEW
    handler = REVIEW[REVIEW.index("ev.target.closest('[data-review-read]')") :]
    assert "leaveReview();" in handler[:200] and "startRead(color);" in handler[:200]


def test_two_chapters_at_most_then_how_many_more() -> None:
    assert "const OPENING_CHAPTERS_SHOWN = 2;" in TRAIL
    body = _body(TRAIL, "openingHtml")
    assert "const left = names.length - OPENING_CHAPTERS_SHOWN;" in body
    assert "left > 0 ? ' · +' + left + (left > 1 ? ' autres' : ' autre') : ''" in body


def test_the_chapter_reviewed_is_said_once() -> None:
    start = _body(REVIEW, "startReview")
    assert "'Révision du répertoire · ' + SIDE_NAMES[color];" in start
    assert "+ (chapter ? ' · ' + chapter : '')" not in start
    assert "chapters: REVIEW.chapter ? [] : REVIEW.chapters" in TRAIL


def test_the_chapter_menus_are_cut_to_their_width() -> None:
    assert "text-overflow: ellipsis" in CSS and "max-width: 16em" in CSS
    assert (
        ".imports-actions { display: flex; gap: 6px; align-items: center; flex-wrap: wrap;" in CSS
    )
    assert ".tab-panel { overflow-x: hidden; }" in CSS


def test_nothing_followed_live_is_a_neutral_status() -> None:
    assert "const IDLE_STATUS = 'Aucune partie suivie';" in RENDER
    body = _body(RENDER, "setIdle")
    assert "classList.add('off')" in body and "textContent = IDLE_STATUS" in body
    assert "if (gameId()) resetAndPoll();\nelse if (!IMPORT_ID) setIdle();" in _js("_live.js.jinja")
    assert "if (!gameId() && !IMPORT_ID) setIdle();" in _body(REVIEW, "leaveReview")
    assert "if (!gameId() && !IMPORT_ID) setIdle();" in _body(
        _js("_rep_read.js.jinja"), "leaveRead"
    )
    assert "if (!gameId()) setIdle();" in _body(_js("_imports.js.jinja"), "closeImport")
