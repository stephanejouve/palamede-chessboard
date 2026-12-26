"""« Copier la ligne » : the line shown as PGN, on the clipboard (feedback of 26/12).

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


COPY = _js("_copy_line.js.jinja")


def test_the_button_sits_above_the_moves_hidden_until_there_is_one(client: TestClient) -> None:
    page = client.get("/").text
    assert (
        '<button type="button" id="copy-line" class="copy-line" hidden>Copier la ligne</button>'
        in page
    )
    assert page.index('id="copy-line"') < page.index('id="moves"')
    # In upd(), called by every path, the closing of a game included.
    assert "renderCopyLine();" in _body(_js("_render.js.jinja"), "upd")
    assert "copyBtn.hidden = (DRILL ? idx : POS.length - 1) < 1;" in _body(COPY, "renderCopyLine")


def test_the_line_is_numbered_as_in_the_list() -> None:
    line = _body(COPY, "lineText")
    assert "const no = fenMoveNo(POS[k - 1].fen);" in line
    assert "if (POS[k].color === 'w') out.push(no + '. ' + POS[k].san);" in line
    # A line opening with Black's move : « 12... Nf6 ».
    assert "out.push((k === 1 ? no + '... ' : '') + POS[k].san);" in line
    # A training copies nothing past the position it asks (#376).
    assert "const last = DRILL ? idx : POS.length - 1;" in line
    # The result of a finished game, never in an exercise.
    assert "lastResult !== '*' && !DRILL && !REVIEW" in line


def test_copied_with_a_fallback_and_never_lost() -> None:
    copy = _body(COPY, "copyLine")
    assert copy.index("navigator.clipboard.writeText(text)") < copy.index("copyByHand(text)")
    assert "'Copie refusée par le navigateur : ' + text" in copy  # shown to select by hand
    assert "document.execCommand('copy')" in _body(COPY, "copyByHand")
