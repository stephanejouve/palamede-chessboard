"""OpenAPI annotations of the import routes (#376), merged by :mod:`.openapi_routes`."""

from __future__ import annotations

from palamede_chessboard.viewer.openapi_schemas import _obj, ref

_ALL = "/api/me/imports"
_ONE = "/api/me/imports/{game_id}"
_POSITIONS = "/api/me/imports/{game_id}/positions"
_DRILL = "/api/me/imports/{game_id}/drill"
_DRILLS = "/api/me/imports/{game_id}/drills"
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
    ("post", _DRILL),
    ("get", _DRILLS),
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
        "viewer (#376, étape 2), avec pour chacune les flèches et cases colorées des commentaires "
        "du PGN (`shapes`, balises Lichess `[%cal]` et `[%csl]`, #395). " + _PRIVATE,
        _TAG,
    ),
    ("post", _DRILL): (
        "S'entraîner sur un passage",
        "Un pas de l'entraînement sur un passage `[start, end)` de la partie, en demi-coups, "
        "côté `side` (#376, étape 3). Sans `uci`, le passage commence (`ply` = `start`) ; "
        "avec `uci`, le coup du joueur à `ply` est jugé contre celui de la partie (cases de "
        "départ et d'arrivée seules). Faux : `correct` false, `expected` dit le coup de la "
        "partie, `ply` ne bouge pas. Juste : `reply` porte la réponse de l'adversaire tant que "
        "le passage continue ; `ply` est la position suivante à jouer, `done` à la fin, avec "
        "`progress` : la série vers la maîtrise (3 réussites sans faute, des jours "
        "différents). Le début ouvre une tentative, un coup faux la marque ratée. 422 pour un "
        "passage ou un pas impossible. " + _PRIVATE,
        _TAG,
    ),
    ("get", _DRILLS): (
        "Mes passages travaillés",
        "Les passages entraînés sur cette partie et leur progression : série en cours, "
        "maîtrise (3 réussites sans faute, des jours différents ; un échec remet à zéro) "
        "(#376, étape 3). " + _PRIVATE,
        _TAG,
    ),
    ("delete", _ONE): (
        "Supprimer une partie importée",
        "La partie et la progression de ses passages. " + _PRIVATE,
        _TAG,
    ),
}

OK_SCHEMAS = {
    ("post", _ALL): "ImportedGameWritten",
    ("get", _ALL): "ImportedGames",
    ("get", _POSITIONS): "PositionsResponse",
    ("post", _DRILL): "DrillStep",
    ("get", _DRILLS): "DrillPassages",
    ("delete", _ONE): "ImportedGameDeleted",
}

MEDIA_TYPES = {("get", _ONE): ("application/x-chess-pgn", {"type": "string"})}

EXTRA_ERRORS = {
    ("post", _ALL): ["409", "413", "422", "502"],
    ("get", _ONE): ["404", "422"],
    ("get", _POSITIONS): ["404", "422"],
    ("post", _DRILL): ["404", "422"],
    ("get", _DRILLS): ["404", "422"],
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

_DAY = {"type": ["string", "null"], "format": "date"}
_PASSAGE = {
    "side": {"type": "string", "enum": ["white", "black"]},
    "start": {"type": "integer"},
    "end": {"type": "integer"},
    "streak": {"type": "integer", "description": "réussites sans faute d'affilée, jours distincts"},
    "streak_day": {**_DAY, "description": "jour de la dernière réussite comptée"},
    "mastered": {"type": "boolean"},
    "mastered_on": _DAY,
    "needed": {"type": "integer", "description": "réussites pour la maîtrise"},
    "attempts": {"type": "integer"},
    "successes": {"type": "integer"},
    "last": {**_DAY, "description": "jour de la dernière tentative terminée"},
}
_PASSAGE_KEYS = list(_PASSAGE)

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
    "DrillMove": _obj(
        {
            "ply": {"type": "integer", "description": "position avant ce coup"},
            "san": {"type": "string"},
            "uci": {"type": "string"},
        },
        ["ply", "san", "uci"],
    ),
    "DrillStep": _obj(
        {
            "correct": {
                "type": ["boolean", "null"],
                "description": "null au début du passage, sinon le verdict du coup joué",
            },
            "expected": {
                "anyOf": [ref("DrillMove"), {"type": "null"}],
                "description": "le coup de la partie à ce demi-coup (joué ou attendu)",
            },
            "reply": {
                "anyOf": [ref("DrillMove"), {"type": "null"}],
                "description": "la réponse de l'adversaire, jouée par le serveur",
            },
            "ply": {"type": "integer", "description": "la position où le joueur répond"},
            "done": {"type": "boolean"},
            "progress": {
                **ref("DrillProgress"),
                "description": "à la fin du passage seulement : la tentative comptée",
            },
        },
        ["correct", "expected", "reply", "ply", "done"],
    ),
    "DrillPassage": _obj(_PASSAGE, _PASSAGE_KEYS),
    "DrillProgress": _obj(
        {
            **_PASSAGE,
            "outcome": {
                "type": "string",
                "enum": ["counted", "same_day", "mastered", "reset", "untracked"],
                "description": "ce que la tentative a fait de la série",
            },
        },
        [*_PASSAGE_KEYS, "outcome"],
    ),
    "DrillPassages": _obj(
        {
            "game_id": {"type": "string"},
            "passages": {"type": "array", "items": ref("DrillPassage")},
        },
        ["game_id", "passages"],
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
