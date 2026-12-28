"""The opening's permanent trail above the comments (#147, step 2).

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


TRAIL = _js("_opening_trail.js.jinja")
REP = _js("_repertoire.js.jinja") + _js("_review.js.jinja")
READ = _js("_rep_read.js.jinja")
RENDER = _js("_render.js.jinja")


def test_the_trail_sits_above_the_comments(client: TestClient) -> None:
    page = client.get("/").text
    trail = page.index('<div class="opening-trail" id="opening-trail" hidden></div>')
    assert trail < page.index('<div class="commentary" id="commentary">')


def test_the_name_is_a_trail_escaped_piece_by_piece_and_nothing_shows_without_one() -> None:
    body = _body(TRAIL, "openingHtml")
    assert "const trail = o ? " in body and ": '';" in body
    assert "escapeHtml(o.eco) + ' · ' + o.name.split(/: |, /).map(escapeHtml).join(' › ')" in body
    assert 'class="opening-name"' in body


def test_the_chapters_follow_the_trail_a_few_at_most() -> None:
    body = _body(TRAIL, "openingHtml")
    assert "if (!names.length) return trail;" in body
    assert "(names.length > 1 ? 'Chapitres : ' : 'Chapitre : ')" in body
    assert "names.slice(0, OPENING_CHAPTERS_SHOWN).map(escapeHtml).join(' · ') + more" in body


def test_each_mode_gives_its_own_name() -> None:
    body = _body(TRAIL, "openingHere")
    # A chapter chosen is said once, by the trail's menu (smoke 0.47.0).
    assert (
        "if (REVIEW) return { opening: REVIEW.opening, chapters: REVIEW.chapter ? [] : REVIEW.chapters };"
        in body
    )
    assert "readOpening(), chapters: readChapters(POS[idx].node)" in body
    assert "return { opening: gameOpening(), chapters: [] };" in body


def test_a_game_asks_its_line_once_and_keeps_the_answer() -> None:
    body = _body(TRAIL, "gameOpening")
    assert "if (POS.length < 2) return null;" in body
    assert "if (key !== GAME_OPENINGS.key) {" in body
    assert "fetchOpenings(key, POS.slice(0, OPENINGS_MAX_FENS).map(p => p.fen));" in body
    fetched = _body(TRAIL, "fetchOpenings")
    assert "fetch('/api/openings'" in fetched
    assert "if (GAME_OPENINGS.key !== key) return;" in fetched  # another line meanwhile


def test_the_trail_follows_every_position_shown_and_hides_when_empty() -> None:
    assert "renderOpeningTrail();" in _body(RENDER, "upd")
    assert "renderOpeningTrail();" in _body(REP, "renderReview")
    body = _body(TRAIL, "renderOpeningTrail")
    assert "openingTrail.hidden = !html;" in body


def test_the_bands_no_longer_carry_the_name() -> None:
    assert "openingHtml" not in REP and "openingHtml" not in READ


def test_a_miss_does_not_rename_the_line_shown() -> None:
    body = _body(REP, "reviewStep")
    miss = body.index("await reviewShowMiss(r, s.judged, settle, true); return;")
    named = body.index("r.opening = s.opening;")
    assert miss < named < body.index("r.chapters = s.chapters;") < body.index("r.done = s.end;")


def test_the_read_names_the_line_by_the_last_known_position_and_the_chapters_ahead() -> None:
    body = _body(READ, "readOpening")
    assert "POS.slice(0, idx + 1)" in body and "found = p.node.opening || found;" in body
    body = _body(READ, "readChapters")
    assert "new Set(node.chapters_ending)" in body
    assert "for (const child of node.children) readChapters(child)" in body


def test_the_trail_has_its_style() -> None:
    css = (TEMPLATES_DIR / "viewer" / "_styles.css.jinja").read_text(encoding="utf-8")
    assert ".opening-trail[hidden] { display: none; }" in css
    assert ".opening-trail .opening-chapter {" in css
