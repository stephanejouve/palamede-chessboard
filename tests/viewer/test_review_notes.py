"""The study's notes in a review (#147, owner's decision of 28/12).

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


REVIEW = _js("_review.js.jinja")
RENDER = _js("_render.js.jinja")


def test_no_arrow_while_a_move_is_asked_the_study_s_once_it_is_played() -> None:
    body = _body(RENDER, "boardShapes")
    assert "if (REVIEW) return reviewPlayable() ? [] : (POS[idx].shapes || []);" in body
    assert body.index("if (REVIEW)") < body.index("if (DRILL) return [];")


def test_each_move_keeps_its_comment_and_shapes_on_the_board() -> None:
    assert "comment: move.comment || '', shapes: move.shapes || [] });" in _body(
        REVIEW, "reviewPush"
    )


def test_the_notes_come_once_the_player_has_answered() -> None:
    step = _body(REVIEW, "reviewStep")
    noted = step.index(
        "r.notes = reviewNote(POS.length > 1 ? POS[POS.length - 1] : null).concat(reviewNote(s.played));"
    )
    # After the verdict, before the player's move is pushed (the position asked is still the last).
    assert step.index("if (!s.judged.right)") < noted < step.index("reviewPush(s.played);")
    # The opponent's reply : said at once only when nothing is left to ask.
    assert "if (s.end) r.notes = (r.notes || []).concat(reviewNote(s.reply));" in step


def test_a_move_taken_back_leaves_no_note() -> None:
    assert "r.notes = [];" in _body(REVIEW, "reviewShowMiss")
    assert "REVIEW = { color, chapter, opening: null, chapters: [], notes: []," in REVIEW


def test_the_notes_are_escaped_and_say_their_move() -> None:
    body = _body(REVIEW, "reviewNotesHtml")
    assert "escapeHtml(n.san)" in body and "escapeHtml(n.comment)" in body
    assert "move && move.comment ? [{ san: move.san, comment: move.comment }] : []" in REVIEW
    assert "reviewNotesHtml(r.notes)" in _body(REVIEW, "reviewHtml")
