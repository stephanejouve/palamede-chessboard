"""Le drag&drop du plateau ne passe jamais par ``viewOnly``.

chessground n'attache ses écouteurs souris qu'à la création, et seulement
si ``viewOnly`` est faux ; ``cg.set()`` ne peut pas changer ``viewOnly``
(src/api.ts : « all config options, except for viewOnly »). Créé en
``viewOnly: true``, le plateau du viewer ne pouvait donc jamais jouer.
Le jeu est ouvert ou fermé par ``movable.color`` seul.
"""

from __future__ import annotations

import re

from palamede_chessboard.viewer.models import TEMPLATES_DIR


def _board_js() -> str:
    return (TEMPLATES_DIR / "viewer" / "_board.js.jinja").read_text()


def test_board_is_created_interactive() -> None:
    init = re.search(r"cg = Chessground\(boardEl, \{(.*?)\n\}\);", _board_js(), re.S)
    assert init is not None
    assert re.search(r"\bviewOnly: false\b", init.group(1))


def test_set_never_toggles_view_only() -> None:
    for call in re.findall(r"cg\.set\(\{(.*?)\}\);", _board_js(), re.S):
        assert "viewOnly" not in call


def test_moves_are_gated_by_movable_color() -> None:
    """Both colours at the live position : the server judges and says why (#332)."""
    assert (
        "color: interactive && !designating() ? (interactive === true ? 'both' : interactive) : undefined"
        in _board_js()
    )


def test_a_click_designates_while_the_band_asks_for_squares() -> None:
    """#350 : a click on a piece was a move attempt, refused off-topic."""
    js = _board_js()
    assert "events: { select: onSquareSelect }," in js
    body = js[js.index("function onSquareSelect(key)") :]
    body = body[: body.index("\n}\n")]
    # Only while designating, and only the player's own pieces.
    assert "if (!side || !cg) return;" in body
    assert "if (piece && piece.color === side) window.toggleDesignated(key);" in body
    # The marks are the field's squares, nothing when the band is gone.
    assert "const marked = designating() ? window.designatedSquares() : [];" in js
    assert "highlight: { custom: new Map(marked.map(k => [k, 'designated'])) }" in js
    # A band shown before the module loaded is marked at once.
    assert js.rstrip().endswith("window.__cgDesignate();")


def test_bounds_are_cleared_at_each_gesture() -> None:
    """#67 : bornes vidées en capture au début de chaque geste, toutes sources."""
    js = _board_js()
    assert "cg.state.dom.bounds.clear()" in js
    loop = re.search(
        r"for \(const type of \[(.*?)\]\) \{\s*boardEl\.addEventListener\(type, (.*?)\);", js, re.S
    )
    assert loop is not None
    assert {t.strip(" '") for t in loop.group(1).split(",")} == {
        "pointerdown",
        "mousedown",
        "touchstart",
    }
    assert "capture: true" in loop.group(2)


def _function_body(js: str, name: str) -> str:
    body = re.search(rf"function {name}\([^)]*\) \{{(.*?)\n\}}", js, re.S)
    assert body is not None, name
    return body.group(1)


def test_refused_move_restores_the_full_server_state() -> None:
    """#67 : un coup refusé laissait ``turnColor`` au camp adverse.

    chessground bascule ``turnColor`` dès le lâcher (``baseUserMove``) ;
    remettre la seule FEN rendait les pièces du joueur inertes, et aucun
    coup suivant ne partait. Le retour arrière réapplique l'état serveur
    complet (FEN, trait, couleur jouable, dernier coup de la partie, #337),
    annule geste et pré-coup ; sans état serveur, efface la surbrillance.
    """
    js = _board_js()
    restore = _function_body(js, "restoreBoard")
    assert "window.__cgSetFen(...cgLast)" in restore
    assert "cg.cancelMove()" in restore
    assert "cg.cancelPremove()" in restore
    assert "lastMove: undefined" in restore
    assert "cgLast = [fen, turn, interactive, lastMove];" in js
    assert "else cg.set({ lastMove: undefined });" in restore
    drop = _function_body(js, "onUserDrop")
    # Les deux chemins d'échec (réponse refusée, erreur réseau) rendent un
    # verdict négatif dans playGameMove (#396) ; tout refus passe par là.
    assert drop.index("if (verdict.ok) return;") < drop.index("restoreBoard();")
    assert drop.count("restoreBoard();") == 1
    assert "cg.set({ fen:" not in drop
    play = (TEMPLATES_DIR / "viewer" / "_play.js.jinja").read_text(encoding="utf-8")
    assert play.count("return { ok: false, message:") >= 3  # pas de partie, refus, réseau


def test_premoves_are_disabled() -> None:
    """Le viewer ne joue jamais de pré-coup : il n'en propose donc pas (#67)."""
    init = re.search(r"cg = Chessground\(boardEl, \{(.*?)\n\}\);", _board_js(), re.S)
    assert init is not None
    assert "premovable: { enabled: false }" in init.group(1)


def test_move_error_stays_until_the_next_attempt() -> None:
    """Le bandeau d'erreur reste lisible jusqu'au coup suivant (#67)."""
    js = _board_js()
    assert "setTimeout" not in _function_body(js, "showMoveError")
    assert "hideMoveError();" in _function_body(js, "onUserDrop")
