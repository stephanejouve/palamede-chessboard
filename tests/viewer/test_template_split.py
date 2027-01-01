"""The viewer template is split into includes (#46) : the page must still
render every part, from the installed package's template directory."""

from __future__ import annotations

from fastapi.testclient import TestClient

from palamede_chessboard.viewer.models import TEMPLATES_DIR
from tests.viewer.conftest import _page_and_scripts

#: One marker per include, taken from its content.
MARKERS = {
    "_styles.css": ".wrap",
    "_state.js": "const params = new URLSearchParams(location.search);",
    "_games_list.js": "function selectGame(id)",
    "_poll.js": "async function pollPositions()",
    "_render.js": "function renderCaptures(fen)",
    "_game_end.js": "function renderGameEnd()",
    "_clock_control.js": "function renderClockControl()",
    "_live.js": "function startEventStream()",
    "_coach.js": "async function loadCoach(again)",
    "_imports.js": "async function loadImports()",
    "_drill.js": "async function drillStep(uci, settle",
    "_repertoire.js": "function repItem(color)",
    "_review.js": "function startReview(color",
    "_rep_read.js": "async function startRead(color)",
    "_layout.js": "function showTab(name)",
    "_reload.js": "async function restoreMode()",
    "_variation_tree.js": "function variationTreeHtml(root, active)",
    "_opening_trail.js": "function renderOpeningTrail()",
    "_copy_line.js": "async function copyLine()",
    "_play.js": "async function playGameMove(uci)",
    "_chessconnect.js": "window.chessconnectAdapter = {",
    "_hardware.js": "function computeHardwareState(",
    "_study_actions.js": "async function playMaiaFromStudy()",
    "_board.js": "import { Chessground }",
}


def test_every_include_is_rendered(client: TestClient) -> None:
    page = _page_and_scripts(client)
    missing = [name for name, marker in MARKERS.items() if marker not in page]
    assert missing == []
    assert "{%" not in page and "{{" not in page


def test_includes_exist_in_template_dir() -> None:
    names = {p.name for p in (TEMPLATES_DIR / "viewer").glob("*.jinja")}
    assert names == {f"{name}.jinja" for name in MARKERS}
