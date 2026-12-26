"""The variation tree in the moves panel (#147, step 3).

Tested as text, like the rest of the viewer ; the rendering is proven end to
end in a browser (see the PR)."""

from __future__ import annotations

from palamede_chessboard.viewer.models import TEMPLATES_DIR


def _js(name: str) -> str:
    return (TEMPLATES_DIR / "viewer" / name).read_text(encoding="utf-8")


def _body(source: str, name: str) -> str:
    start = source.index(f"function {name}(")
    end = source.index("\n}\n", start)
    return source[start:end]


TREE = _js("_variation_tree.js.jinja")
RENDER = _js("_render.js.jinja")


def test_the_read_shows_the_whole_tree_in_the_moves_panel() -> None:
    body = _body(RENDER, "list")
    assert "if (REP_READ) {" in body
    assert "m.innerHTML = variationTreeHtml(REP_READ.tree, readPath().join('.'));" in body
    # Before the flat list : a game keeps it.
    assert body.index("variationTreeHtml") < body.index("for (let k = 1; k <= lastShown; k++)")


def test_each_alternative_follows_the_move_it_replaces_in_its_own_block() -> None:
    body = _body(TREE, "vtLine")
    assert "const [main, ...others] = node.children;" in body
    assert (
        "'<div class=\"vt-var\">' + vtMove(node, alt, at, true, active) + vtLine(alt, at, active, false)"
        in body
    )
    assert "numbered = true;" in body  # « N… » again when the main line resumes


def test_numbers_are_white_s_or_a_black_move_opening_a_line() -> None:
    body = _body(TREE, "vtMove")
    assert "fenTurn(parent.fen) === 'w' ? no + '.' : (numbered ? no + '...' : '')" in body


def test_the_moves_to_avoid_and_the_opponent_s_mistakes_have_their_badge() -> None:
    body = _body(TREE, "vtMove")
    assert "child.avoid ? VT_AVOID : (VT_BAD.has(child.glyph) ? VT_TRAP : '')" in body
    assert "const VT_BAD = new Set(['?', '??', '?!']);" in TREE
    assert "⚠ à éviter" in TREE and ">piège<" in TREE


def test_the_move_is_escaped_and_carries_its_path() -> None:
    body = _body(TREE, "vtMove")
    assert "escapeHtml(child.san + child.glyph)" in body
    assert "data-vt=\"' + key + '\"" in body
    assert "(key === active ? ' act' : '')" in body


def test_a_move_clicked_is_the_position_shown_in_the_read_only() -> None:
    handler = TREE[TREE.index("document.getElementById('moves').addEventListener") :]
    assert "if (!button || !REP_READ) return;" in handler
    assert "readLine(path);" in handler and "idx = path.length;" in handler


def test_the_tree_has_its_style() -> None:
    css = (TEMPLATES_DIR / "viewer" / "_styles.css.jinja").read_text(encoding="utf-8")
    assert ".vt-main > .mv { font-weight: 600; }" in css
    assert ".vt-var {" in css and ".vt-badge.avoid {" in css and ".vt-badge.trap {" in css
