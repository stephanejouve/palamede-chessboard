"""« Réviser ce chapitre » in the viewer (#147, step 2b).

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
REVIEW = _js("_review.js.jinja")


def test_the_choice_is_offered_from_two_chapters_on_each_name_escaped() -> None:
    body = _body(REP, "repChapterSelect")
    assert "if (!q || !q.chapters || q.chapters.length < 2) return '';" in body
    assert '<option value="">Tout le répertoire</option>' in body
    assert "'<option value=\"' + escapeHtml(c.name) + '\">' + escapeHtml(c.name)" in body
    assert 'repChapterSelect(color) + \'<button type="button" data-rep="review">' in REP


def test_the_review_starts_on_the_chapter_chosen() -> None:
    assert "const chosen = item.querySelector('[data-rep-chapter]');" in REP
    assert "startReview(item.dataset.color, (chosen && chosen.value) || null)" in REP
    start = _body(REVIEW, "startReview")
    assert "function startReview(color, chapter = null)" in start
    assert "REVIEW = { color, chapter," in start
    assert "startReview(REVIEW.color, REVIEW.chapter)" in REVIEW  # « Ligne suivante »


def test_each_step_sends_the_chapter_and_the_title_names_it() -> None:
    assert "{ moves, move: uci, chapter: r.chapter }" in _body(REVIEW, "reviewStep")
    assert "(r.chapter ? ' · ' + escapeHtml(r.chapter) : '')" in _body(REVIEW, "reviewHtml")


def test_a_right_move_off_the_chapter_is_counted_once_then_taken_back() -> None:
    step = _body(REVIEW, "reviewStep")
    off = step.index(
        "if (s.judged.off_chapter) { await reviewShowMiss(r, s.judged, settle, false); return; }"
    )
    assert off < step.index(
        "if (!s.judged.right) { await reviewShowMiss(r, s.judged, settle, true); return; }"
    )
    shown = _body(REVIEW, "reviewShowMiss")
    assert "if (missed) { r.wrong += 1;" in shown
    assert "else { r.right += 1; r.note = REVIEW_OFF_CHAPTER(judged); }" in shown
    assert "r.retrying = missed ? 'miss' : 'off';" in shown
    # The chapter's move played next : not counted a second time.
    assert "r.retrying === 'miss' ? REVIEW_RETRIED : REVIEW_BACK_IN_CHAPTER" in step
