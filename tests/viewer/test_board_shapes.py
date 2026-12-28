"""The arrows and squares of a study in the viewer (#395).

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


BOARD = _js("_board.js.jinja")


def test_the_board_draws_the_shapes_it_is_given() -> None:
    start = BOARD.index("window.__cgSetShapes = function(shapes)")
    assert "cg.setAutoShapes(shapes || [])" in BOARD[start : BOARD.index("};", start)]


def test_an_empty_board_keeps_no_arrow() -> None:
    start = BOARD.index("if (!fen) {", BOARD.index("window.__cgSetFen = function"))
    empty = BOARD[start : BOARD.index("return;", start)]
    assert "cg.setAutoShapes([])" in empty


def test_each_draw_replaces_the_shapes_and_hides_them_while_a_move_is_asked() -> None:
    draw = _body(_js("_render.js.jinja"), "draw")
    # The next move is often the arrow : none during a training or a review.
    assert "window.__cgSetShapes(boardShapes())" in draw
    shapes = _body(_js("_render.js.jinja"), "boardShapes")
    # A review : none while a move is asked, the study's once it is played (#147, 28/12).
    assert "if (REVIEW) return reviewPlayable() ? [] : (POS[idx].shapes || []);" in shapes
    assert "if (DRILL) return [];" in shapes
    # The PGN's own shapes, then a coach's on a server game (#395, PR 2).
    assert "(POS[idx].shapes || []).concat(drawn)" in shapes
    assert "gameId() ? (ANNOTATIONS[idx] || []) : []" in shapes
    assert draw.index("window.__cgSetFen(") < draw.index("window.__cgSetShapes(")
