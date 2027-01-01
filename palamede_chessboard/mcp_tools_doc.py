"""``docs/mcp-tools.json`` : the MCP tools, generated from the code, and their HTTP twins (#269).

Same model as :mod:`palamede_chessboard.viewer.openapi_doc` for the HTTP API
(#264) : the committed document must equal what this module builds, or
``tests/mcp/test_mcp_tools_doc.py`` fails. Regenerate after a tool change,
and commit the result :

    poetry run python -m palamede_chessboard.mcp_tools_doc

**Parity** (#328 : one operation, the same rules on every medium). Every
route of ``docs/openapi.json`` names the MCP tool that triggers the same
server operation, or the reason it has none ; every tool names its route, or
the reason it has none. A route or a tool missing from these tables fails
the parity test : a new route decides its MCP twin at once. The reasons
that are open gaps point to their issue (#267 list_games and positions)
and disappear as they are delivered.

The document carries no version : release-please would have to bump it
(``extra-files``, #271) for nothing, the tools do not change at a release.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from palamede_chessboard._mcp_tool_schemas import TOOL_SCHEMAS
from palamede_chessboard.viewer import openapi_routes

DOC_PATH = Path(__file__).resolve().parents[1] / "docs" / "mcp-tools.json"

#: HTTP route → the MCP tool that triggers the same server operation.
ROUTE_TOOLS: dict[tuple[str, str], str] = {
    ("get", "/api/clock"): "chess_clock_state",
    ("get", "/api/coach/exercises"): "chess_coach_exercises",
    ("post", "/api/coach/exercises/{exercise_id}/start"): "chess_coach_start",
    ("post", "/api/coach/exercises/{exercise_id}/answer"): "chess_coach_answer",
    ("get", "/api/coach/progress"): "chess_coach_progress",
    ("get", "/api/coach/reports/{game_id}"): "chess_coach_report",
    ("get", "/api/commentary"): "chess_get_commentary",
    ("post", "/api/commentary"): "chess_post_commentary",
    ("get", "/api/annotations"): "chess_get_board_annotations",
    ("post", "/api/annotations"): "chess_set_board_annotations",
    ("delete", "/api/annotations"): "chess_clear_board_annotations",
    ("get", "/api/me/repertoire/{color}/chapters"): "chess_list_repertoire_chapters",
    ("get", "/api/me/repertoire/{color}/explain"): "chess_explain_repertoire_position",
    ("get", "/api/elo"): "chess_get_elo",
    ("get", "/api/engine/live"): "chess_analyze_position",
    ("get", "/api/games"): "chess_list_games",
    ("post", "/api/games"): "chess_create_game",
    ("post", "/api/games/{game_id}/clock/start"): "chess_clock_start",
    ("post", "/api/games/{game_id}/draw/accept"): "chess_agree_draw",
    ("post", "/api/games/{game_id}/draw/decline"): "chess_decline_draw",
    ("post", "/api/games/{game_id}/draw/offer"): "chess_offer_draw",
    ("post", "/api/games/{game_id}/move"): "chess_play_move",
    ("post", "/api/games/{game_id}/resign"): "chess_resign",
    ("get", "/api/games/{game_id}/seat"): "chess_seat",
    ("post", "/api/lessons"): "chess_create_lesson",
    ("get", "/api/me"): "chess_whoami",
    ("get", "/api/raw"): "chess_get_raw_pgn",
}

_TABLIER = (
    "Pont du Tablier (eBoard Chessnut) : déclaration et synchronisation d'un échiquier "
    "physique, sans objet pour un agent."
)
_SVG = "Rendu SVG pour le navigateur."
_OWN_TOKENS = (
    "#351 : gérer ses jetons demande une identité, et le MCP n'authentifie pas encore (#34) ; "
    "un agent gère les siens par la commande palamede-players."
)
_PAIRING = (
    "#351 : l'appairage d'un échiquier se fait entre l'échiquier et la page /appairer ; un "
    "agent a déjà son jeton."
)
_BROWSER_SESSION = (
    "#351 : le cookie de session d'un navigateur ; un agent envoie son jeton en Bearer à "
    "chaque appel."
)
_ADMIN = (
    "#362 : l'administration des comptes se fait depuis la page du viewer, jeton de "
    "récupération de l'administrateur redemandé ; l'exploitant a palamede-players."
)

_REPERTOIRE = (
    "#373 : le répertoire appartient au joueur du jeton ; ses outils MCP attendent que le MCP "
    "refuse l'appelant non authentifié (mode strict, #268)."
)
_IMPORTS = (
    "#376 : une partie importée est privée au joueur du jeton ; chess_import_game attend, comme "
    "le répertoire, que le MCP refuse l'appelant non authentifié (mode strict, #268)."
)

#: HTTP route without an MCP tool → why.
ROUTES_WITHOUT_TOOL: dict[tuple[str, str], str] = {
    ("get", "/"): "Page HTML du viewer.",
    ("get", "/api/board.svg"): _SVG,
    ("get", "/api/piece.svg"): _SVG,
    ("get", "/api/health"): "Santé HTTP du viewer ; le serveur MCP répond sur /healthz.",
    ("post", "/api/openings"): (
        "Fil d'Ariane de la page (#147) ; un agent lit le nom de l'ouverture dans "
        "chess_explain_repertoire_position ou le PGN."
    ),
    ("get", "/api/bots"): (
        "#93, #320 : les bots d'entraînement Maia ne jouent que contre un humain depuis le "
        "viewer ou le Tablier ; aucun outil MCP ne les expose."
    ),
    ("get", "/api/games/{game_id}/stream"): (
        "Server-Sent Events ; le MCP est en requête-réponse, un agent relit chess_view_state."
    ),
    ("post", "/api/games/{game_id}/board"): _TABLIER,
    ("post", "/api/games/{game_id}/synced"): _TABLIER,
    ("post", "/api/hardware/status"): _TABLIER,
    ("get", "/api/hardware/status"): _TABLIER,
    ("post", "/api/games/{game_id}/clock/off"): (
        "La partie se joue sans pendule, définitivement (#316) : commande du viewer et du "
        "Tablier. Un agent crée sa partie sans cadence (chess_create_game) ; couper la "
        "pendule d'une partie en cours par MCP reste à décider (#325)."
    ),
    ("get", "/api/positions"): (
        "#267 : pas d'équivalent direct ; chess_view_state donne l'historique SAN et les "
        "positions sont à recalculer."
    ),
    ("get", "/api/me/tokens"): _OWN_TOKENS,
    ("delete", "/api/me/tokens/{token_id}"): _OWN_TOKENS,
    ("post", "/api/session"): _BROWSER_SESSION,
    ("post", "/api/session/logout"): _BROWSER_SESSION,
    ("post", "/api/me/recovery"): (
        "#351 : le jeton de récupération ne sert qu'à rouvrir une session de navigateur ; un "
        "agent n'en a pas l'usage."
    ),
    ("get", "/appairer"): "Page HTML de l'appairage d'un échiquier (#351).",
    ("post", "/api/device/code"): _PAIRING,
    ("post", "/api/device/token"): _PAIRING,
    ("post", "/api/device/lookup"): _PAIRING,
    ("post", "/api/device/approve"): _PAIRING,
    ("post", "/api/players"): (
        "#351 : l'inscription ouverte se fait depuis la page du viewer, qui reçoit le cookie ; "
        "un compte d'agent est créé par l'exploitant (palamede-players)."
    ),
    ("get", "/api/admin/players"): _ADMIN,
    ("post", "/api/admin/players/{player_id}/disable"): _ADMIN,
    ("post", "/api/admin/players/{player_id}/enable"): _ADMIN,
    ("post", "/api/admin/players/{player_id}/delete"): _ADMIN,
    ("post", "/api/admin/players/{player_id}/tokens/{token_id}/revoke"): _ADMIN,
    ("get", "/api/me/repertoire"): _REPERTOIRE,
    ("get", "/api/me/repertoire/{color}"): _REPERTOIRE,
    ("put", "/api/me/repertoire/{color}"): _REPERTOIRE,
    ("delete", "/api/me/repertoire/{color}"): _REPERTOIRE,
    ("post", "/api/me/repertoire/{color}/merge"): _REPERTOIRE,
    ("get", "/api/me/repertoire/{color}/review"): _REPERTOIRE,
    ("post", "/api/me/repertoire/{color}/review/step"): _REPERTOIRE,
    ("get", "/api/me/repertoire/{color}/tree"): _REPERTOIRE,
    ("post", "/api/me/imports"): _IMPORTS,
    ("get", "/api/me/imports"): _IMPORTS,
    ("get", "/api/me/imports/{game_id}"): _IMPORTS,
    ("get", "/api/me/imports/{game_id}/positions"): _IMPORTS,
    ("post", "/api/me/imports/{game_id}/drill"): _IMPORTS,
    ("get", "/api/me/imports/{game_id}/drills"): _IMPORTS,
    ("delete", "/api/me/imports/{game_id}"): _IMPORTS,
}

#: MCP tool without an HTTP route → why.
TOOLS_WITHOUT_ROUTE: dict[str, str] = {
    "chess_view_state": (
        "Instantané d'une partie (métadonnées, FEN, ply, historique, résultat) : en HTTP, "
        "GET /api/positions et GET /api/raw le couvrent en deux lectures ; écart noté dans #267."
    ),
    "chess_board_facts": (
        "Faits vérifiables sur une position, sans évaluation, pour la lecture d'un agent ; le "
        "viewer montre l'échiquier et n'a pas de route de faits."
    ),
    "chess_analyze_game": (
        "Analyse de chaque demi-coup d'une partie finie, coups classés ; le viewer n'évalue "
        "que la position courante (GET /api/engine/live)."
    ),
    "chess_get_my_mistakes": (
        "Sous-ensemble des coups d'un joueur classés par chess_analyze_game ; le rapport coach "
        "HTTP (GET /api/coach/reports/{game_id}) est d'une autre nature et dispose de "
        "chess_coach_report (#265)."
    ),
    "chess_get_player_preferences": (
        "Préférence max_concurrent du matchmaking entre agents (#38) ; le viewer ne fait pas "
        "de matchmaking."
    ),
    "chess_set_player_preferences": (
        "Préférence max_concurrent du matchmaking entre agents (#38) ; le viewer ne fait pas "
        "de matchmaking."
    ),
}


def route_label(method: str, path: str) -> str:
    """``("post", "/api/games")`` → ``POST /api/games``."""
    return f"{method.upper()} {path}"


def http_twin(tool: str) -> str | None:
    """The route of ``tool``, ``None`` when it has none."""
    return next((route_label(m, p) for (m, p), t in ROUTE_TOOLS.items() if t == tool), None)


def build_doc() -> dict:
    """The document : the tools in their order, each with its schema and its HTTP twin."""
    tools = []
    for tool in TOOL_SCHEMAS:
        entry: dict = {
            "name": tool.name,
            "description": tool.description,
            "inputSchema": tool.inputSchema,
            "http": http_twin(tool.name),
        }
        if entry["http"] is None:
            entry["http_note"] = TOOLS_WITHOUT_ROUTE[tool.name]
        tools.append(entry)
    without = {route_label(m, p): why for (m, p), why in ROUTES_WITHOUT_TOOL.items()}
    return {
        "routes": sorted(route_label(m, p) for m, p in openapi_routes.DOCS),
        "tools": tools,
        "routes_without_tool": dict(sorted(without.items())),
    }


def write(path: Path = DOC_PATH) -> None:
    """Write the document, UTF-8, two-space indent, trailing newline."""
    path.write_text(json.dumps(build_doc(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    write()
    print(f"written {DOC_PATH}", file=sys.stderr)
