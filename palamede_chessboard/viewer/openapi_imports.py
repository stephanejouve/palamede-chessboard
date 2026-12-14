"""OpenAPI annotations of the import routes (#376), merged by :mod:`.openapi_routes`."""

from __future__ import annotations

from palamede_chessboard.viewer.openapi_schemas import _obj, ref

_ALL = "/api/me/imports"
_ONE = "/api/me/imports/{game_id}"
_POSITIONS = "/api/me/imports/{game_id}/positions"
_TAG = "parties"
_PRIVATE = (
    "Une partie importée n'est visible que de son propriétaire : pour tout autre joueur, 404 "
    "comme une partie inexistante. "
)

TOKEN_ROUTES = {
    ("post", _ALL),
    ("get", _ALL),
    ("get", _ONE),
    ("get", _POSITIONS),
    ("delete", _ONE),
}

#: (summary, description, tag)
DOCS: dict[tuple[str, str], tuple[str, str, str]] = {
    ("post", _ALL): (
        "Importer une partie jouée ailleurs",
        "Corps `{pgn}` ou `{url}` (lien `lichess.org`), l'un ou l'autre. Une seule partie, "
        "terminée, aux coups légaux ; hors Elo. Les en-têtes dont le nom contient token, secret, "
        "password ou auth sont retirés avant toute écriture ; leurs noms reviennent dans "
        "`stripped_headers`. 409 si déjà importée, 413 au-delà de 256 Kio, 422 sinon refusée, "
        "502 si Lichess ne répond pas (#376).",
        _TAG,
    ),
    ("get", _ALL): (
        "Mes parties importées",
        "Les parties importées par le joueur du jeton, la plus récente d'abord. Elles "
        "n'apparaissent jamais dans `/api/games`. " + _PRIVATE,
        _TAG,
    ),
    ("get", _ONE): (
        "Exporter une partie importée",
        "Le PGN tel que rangé, sans les en-têtes retirés. " + _PRIVATE,
        _TAG,
    ),
    ("get", _POSITIONS): (
        "Rejouer une partie importée",
        "Les positions coup par coup, sous la forme de `/api/positions`, pour la rejouer dans le "
        "viewer (#376, étape 2). " + _PRIVATE,
        _TAG,
    ),
    ("delete", _ONE): (
        "Supprimer une partie importée",
        _PRIVATE,
        _TAG,
    ),
}

OK_SCHEMAS = {
    ("post", _ALL): "ImportedGameWritten",
    ("get", _ALL): "ImportedGames",
    ("get", _POSITIONS): "PositionsResponse",
    ("delete", _ONE): "ImportedGameDeleted",
}

MEDIA_TYPES = {("get", _ONE): ("application/x-chess-pgn", {"type": "string"})}

EXTRA_ERRORS = {
    ("post", _ALL): ["409", "413", "422", "502"],
    ("get", _ONE): ["404", "422"],
    ("get", _POSITIONS): ["404", "422"],
    ("delete", _ONE): ["404", "422"],
}

NO_403 = set(TOKEN_ROUTES)

_SUMMARY = {
    "game_id": {"type": "string", "description": "import.lichess.<id> ou import.<empreinte>"},
    "white": {"type": "string"},
    "black": {"type": "string"},
    "result": {"type": "string", "enum": ["1-0", "0-1", "1/2-1/2"]},
    "date": {"type": "string", "description": "en-tête Date du PGN"},
    "site": {"type": "string"},
    "plies": {"type": "integer", "description": "demi-coups joués"},
    "imported": {"type": "string", "format": "date-time"},
}
_SUMMARY_KEYS = list(_SUMMARY)

SCHEMAS: dict[str, dict] = {
    "ImportedGame": _obj(_SUMMARY, _SUMMARY_KEYS),
    "ImportedGames": _obj(
        {"player": {"type": "string"}, "games": {"type": "array", "items": ref("ImportedGame")}},
        ["player", "games"],
    ),
    "ImportedGameWritten": _obj(
        {
            "player": {"type": "string"},
            **_SUMMARY,
            "stripped_headers": {
                "type": "array",
                "items": {"type": "string"},
                "description": "noms des en-têtes retirés, jamais leurs valeurs",
            },
        },
        ["player", *_SUMMARY_KEYS, "stripped_headers"],
    ),
    "ImportedGameDeleted": _obj(
        {
            "player": {"type": "string"},
            "game_id": {"type": "string"},
            "deleted": {"type": "boolean"},
        },
        ["player", "game_id", "deleted"],
    ),
}
