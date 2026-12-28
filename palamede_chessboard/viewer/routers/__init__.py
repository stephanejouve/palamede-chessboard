"""Per-domain ``APIRouter`` factories for the viewer (BT-007 split).

See each submodule for details :

* :mod:`palamede_chessboard.viewer.routers.games` — listing, raw, move.
* :mod:`palamede_chessboard.viewer.routers.positions` — positions, SVG.
* :mod:`palamede_chessboard.viewer.routers.realtime` — SSE, clock, engine, commentary.
* :mod:`palamede_chessboard.viewer.routers.elo` — rating board.
* :mod:`palamede_chessboard.viewer.routers.players` — who a token is.
* :mod:`palamede_chessboard.viewer.routers.coach` — exercises and reports (#95).
* :mod:`palamede_chessboard.viewer.routers.lessons` — lessons (#323).
* :mod:`palamede_chessboard.viewer.routers.devices` — pairing a board (#351 §4, #227).
* :mod:`palamede_chessboard.viewer.routers.admin` — administration of the accounts (#362).
* :mod:`palamede_chessboard.viewer.routers.repertoire` — the player's opening repertoire (#373).
* :mod:`palamede_chessboard.viewer.routers.imports` — games imported from elsewhere (#376).
* :mod:`palamede_chessboard.viewer.routers.annotations` — a coach's shapes on the board (#395).
* :mod:`palamede_chessboard.viewer.routers.openings` — the opening's name along a line (#147).
* :mod:`palamede_chessboard.viewer.routers.hardware` — unified eBoard status pill (#147 step 5).
"""

from palamede_chessboard.viewer.routers.admin import build_admin_router
from palamede_chessboard.viewer.routers.annotations import build_annotations_router
from palamede_chessboard.viewer.routers.coach import build_coach_router
from palamede_chessboard.viewer.routers.devices import build_devices_router
from palamede_chessboard.viewer.routers.elo import build_elo_router
from palamede_chessboard.viewer.routers.games import build_games_router
from palamede_chessboard.viewer.routers.hardware import build_hardware_router
from palamede_chessboard.viewer.routers.imports import build_imports_router
from palamede_chessboard.viewer.routers.lessons import build_lessons_router
from palamede_chessboard.viewer.routers.openings import build_openings_router
from palamede_chessboard.viewer.routers.players import build_players_router
from palamede_chessboard.viewer.routers.positions import build_positions_router
from palamede_chessboard.viewer.routers.realtime import build_realtime_router
from palamede_chessboard.viewer.routers.repertoire import build_repertoire_router
from palamede_chessboard.viewer.routers.repertoire_read import build_repertoire_read_router

__all__ = [
    "build_admin_router",
    "build_annotations_router",
    "build_coach_router",
    "build_devices_router",
    "build_elo_router",
    "build_games_router",
    "build_hardware_router",
    "build_imports_router",
    "build_lessons_router",
    "build_openings_router",
    "build_players_router",
    "build_positions_router",
    "build_realtime_router",
    "build_repertoire_read_router",
    "build_repertoire_router",
]
