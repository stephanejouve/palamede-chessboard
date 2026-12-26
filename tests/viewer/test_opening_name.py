"""The line's opening name in the review and read bands.

Tested as text, like the rest of the viewer ; the behaviour is proven end to
end in a browser (see the PR)."""

from __future__ import annotations

from palamede_chessboard.viewer.models import TEMPLATES_DIR


def _js(name: str) -> str:
    return (TEMPLATES_DIR / "viewer" / name).read_text(encoding="utf-8")


def _body(source: str, name: str) -> str:
    start = source.index(f"function {name}(")
    end = source.index("\n}\n", start)
    return source[start:end]


REP = _js("_repertoire.js.jinja")
READ = _js("_rep_read.js.jinja")


def test_the_name_is_a_trail_escaped_piece_by_piece_and_nothing_shows_without_one() -> None:
    body = _body(REP, "openingHtml")
    assert "const trail = o ? " in body and ": '';" in body
    assert "escapeHtml(o.eco) + ' · ' + o.name.split(/: |, /).map(escapeHtml).join(' › ')" in body
    assert 'class="drill-opening"' in body


def test_the_chapters_follow_the_trail_a_few_at_most() -> None:
    body = _body(REP, "openingHtml")
    assert "if (!names.length) return trail;" in body
    assert "(names.length > 1 ? 'Chapitres : ' : 'Chapitre : ')" in body
    assert "names.slice(0, OPENING_CHAPTERS_SHOWN).map(escapeHtml).join(' · ') + more" in body
    assert "const OPENING_CHAPTERS_SHOWN = 3;" in REP


def test_the_review_band_names_its_line_under_its_title() -> None:
    assert "+ '</span>' + openingHtml(r.opening, r.chapters);" in _body(REP, "reviewHtml")
    assert "REVIEW = { color, opening: null, chapters: []," in _body(REP, "startReview")


def test_a_miss_does_not_rename_the_line_shown() -> None:
    body = _body(REP, "reviewStep")
    miss = body.index("await reviewShowMiss(r, s.judged, settle); return;")
    named = body.index("r.opening = s.opening;")
    assert miss < named < body.index("r.chapters = s.chapters;") < body.index("r.done = s.end;")


def test_the_read_band_names_the_line_by_the_last_known_position() -> None:
    body = _body(READ, "readOpening")
    assert "POS.slice(0, idx + 1)" in body and "found = p.node.opening || found;" in body
    assert "+ openingHtml(readOpening(), readChapters(here.node));" in _body(READ, "readHtml")


def test_the_read_band_gives_the_chapters_of_the_lines_ahead() -> None:
    body = _body(READ, "readChapters")
    assert "new Set(node.chapters)" in body
    assert "for (const child of node.children) readChapters(child)" in body


def test_the_name_has_its_style() -> None:
    css = (TEMPLATES_DIR / "viewer" / "_styles.css.jinja").read_text(encoding="utf-8")
    assert ".drill-band .drill-opening { width: 100%; color: var(--text-muted); }" in css
    assert ".drill-band .drill-chapter { width: 100%;" in css
