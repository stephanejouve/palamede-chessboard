"""OpenAPI annotations of the opening's trail (#147), merged by :mod:`.openapi_routes`."""

from __future__ import annotations

from palamede_chessboard.viewer.openapi_repertoire_read import OPENING
from palamede_chessboard.viewer.openapi_schemas import _obj

_PATH = "/api/openings"

TOKEN_ROUTES: set[tuple[str, str]] = set()

#: (summary, description, tag)
DOCS: dict[tuple[str, str], tuple[str, str, str]] = {
    ("post", _PATH): (
        "Nommer l'ouverture le long d'une ligne",
        "Corps `{fens}` : les positions de la ligne montrée, dans l'ordre (401 au plus, FEN de "
        "120 caractères au plus). Réponse `openings` : pour chacune, le code ECO et le nom de "
        "la ligne jusqu'à elle, c'est-à-dire de la dernière position que la table d'ouvertures "
        "Lichess (CC0) connaît ; `null` tant qu'aucune. Le fil d'Ariane permanent du viewer "
        "(#147). Public : rien n'est rangé ni lu d'une partie. FEN illisible : 422.",
        "analyse",
    ),
}

OK_SCHEMAS = {("post", _PATH): "Openings"}

EXTRA_ERRORS = {("post", _PATH): ["422"]}

NO_403 = {("post", _PATH)}

SCHEMAS: dict[str, dict] = {
    "Openings": _obj(
        {
            "openings": {
                "type": "array",
                "items": OPENING,
                "description": "une entrée par FEN envoyée, dans le même ordre",
            },
        },
        ["openings"],
    ),
    "MaiaBots": _obj(
        {
            "bots": {
                "type": "array",
                "items": _obj(
                    {
                        "player_id": {"type": "string"},
                        "display_name": {"type": "string"},
                        "elo": {"type": "integer"},
                    },
                    ["player_id", "display_name", "elo"],
                ),
            }
        },
        ["bots"],
        "Comptes bot-maia-<elo> actifs du registre, triés par Elo (#320).",
    ),
}
