"""A reload keeps the mode shown (smoke 0.47.0 of the owner, point 1).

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


RELOAD = _js("_reload.js.jinja")
POLL = _js("_poll.js.jinja")
READ = _js("_rep_read.js.jinja")
REVIEW = _js("_review.js.jinja")


def test_the_url_names_the_mode_shown() -> None:
    body = _body(POLL, "updateUrl")
    assert "p.set('review', REVIEW.color);" in body
    assert "if (REVIEW.chapter) p.set('chapter', REVIEW.chapter);" in body
    assert "p.set('read', REP_READ.color);" in body
    assert "if (path.length) p.set('path', path.join('.'));" in body
    assert body.index("p.set('review'") < body.index("history.replaceState")


def test_the_url_follows_the_read_and_drops_a_mode_left() -> None:
    assert "if (REP_READ) updateUrl();" in _body(READ, "renderRead")
    assert "updateUrl();  // the mode leaves the URL" in _body(READ, "leaveRead")
    assert "updateUrl();  // the mode leaves the URL" in _body(REVIEW, "leaveReview")


def test_only_well_formed_values_are_taken_from_the_url() -> None:
    assert "['white', 'black'].includes(c) ? c : ''" in RELOAD
    assert r"filter(s => /^\d{1,3}$/.test(s)).map(Number)" in RELOAD


def test_a_stale_path_stops_at_the_deepest_position_the_tree_holds() -> None:
    body = _body(RELOAD, "readValidPath")
    assert "if (!node.children[k]) break;" in body


def test_the_mode_is_opened_again_once_the_session_is_known() -> None:
    body = _body(RELOAD, "restoreMode")
    assert "await loadRepertoire();" in body and "startReview(m.review, m.chapter);" in body
    assert "await startRead(m.read);" in body
    assert "const path = readValidPath(m.path);" in body
    # Once only : the pending mode is dropped before the first await, so a
    # second palamede-session during the restoring finds nothing to do (review
    # Admin #427 : checkSession dispatches it again at each change).
    assert "URL_MODE_PENDING = null;" in body
    assert body.index("URL_MODE_PENDING = null;") < body.index("await")
    handler = RELOAD[RELOAD.index("document.addEventListener('palamede-session'") :]
    assert handler.index("if (!URL_MODE_PENDING) return;") < handler.index("restoreMode();")
    assert "if (signedIn()) { restoreMode(); return; }" in handler
    # Nobody signed in : the repertoire is a player's, the mode is dropped.
    assert (
        "if (KEY_WHO.state === 'none' || KEY_WHO.state === 'refused') URL_MODE_PENDING = null;"
        in handler
    )
