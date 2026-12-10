"""OpenAPI annotations of the repertoire routes (#373), merged by :mod:`.openapi_routes`."""

from __future__ import annotations

from palamede_chessboard.viewer.openapi_schemas import _obj, ref

_ALL = "/api/me/repertoire"
_ONE = "/api/me/repertoire/{color}"
_TAG = "répertoire"
_VERSION = (
    "`If-Match` : la version lue (l'`ETag` de la lecture). Sans elle, 428 quand la couleur "
    "existe déjà ; périmée (autre appareil passé entre-temps), 412. "
)

TOKEN_ROUTES = {("get", _ALL), ("get", _ONE), ("put", _ONE), ("delete", _ONE)}

#: (summary, description, tag)
DOCS: dict[tuple[str, str], tuple[str, str, str]] = {
    ("get", _ALL): (
        "Mon répertoire",
        "Par couleur (`white`, `black`), ce qui est rangé : nombre de lignes et de positions, "
        "version, date ; `null` si rien. Toujours le répertoire du joueur du jeton (#373).",
        _TAG,
    ),
    ("get", _ONE): (
        "Exporter une couleur de mon répertoire",
        "Le PGN standard avec variantes, tel que rangé, et sa version dans l'en-tête `ETag`. "
        "404 si la couleur est vide.",
        _TAG,
    ),
    ("put", _ONE): (
        "Importer ou remplacer une couleur",
        "Corps `{pgn}` : une seule partie, depuis la position initiale, au moins un coup ; sinon "
        "422 et rien n'est écrit. " + _VERSION,
        _TAG,
    ),
    ("delete", _ONE): (
        "Supprimer une couleur de mon répertoire",
        "404 si la couleur est vide. " + _VERSION,
        _TAG,
    ),
}

OK_SCHEMAS = {
    ("get", _ALL): "Repertoire",
    ("put", _ONE): "RepertoireWritten",
    ("delete", _ONE): "RepertoireDeleted",
}

MEDIA_TYPES = {("get", _ONE): ("application/x-chess-pgn", {"type": "string"})}

EXTRA_ERRORS = {
    ("get", _ONE): ["404", "422"],
    ("put", _ONE): ["412", "422", "428"],
    ("delete", _ONE): ["404", "412", "422", "428"],
}

NO_403 = {("get", _ALL), ("get", _ONE)}

_COLOR = {"type": "string", "enum": ["white", "black"]}
_SUMMARY = {
    "color": _COLOR,
    "lines": {"type": "integer", "description": "feuilles de l'arbre : lignes à réviser"},
    "positions": {"type": "integer", "description": "coups rangés, variantes comprises"},
    "version": {"type": "string", "description": "à renvoyer en If-Match"},
    "updated": {"type": "string", "format": "date-time"},
}
_SUMMARY_KEYS = ["color", "lines", "positions", "version", "updated"]

SCHEMAS: dict[str, dict] = {
    "RepertoireSummary": _obj(_SUMMARY, _SUMMARY_KEYS),
    "Repertoire": _obj(
        {
            "player": {"type": "string"},
            "colors": _obj(
                {
                    c: {"anyOf": [ref("RepertoireSummary"), {"type": "null"}]}
                    for c in ("white", "black")
                },
                ["white", "black"],
            ),
        },
        ["player", "colors"],
    ),
    "RepertoireWritten": _obj(
        {"player": {"type": "string"}, **_SUMMARY}, ["player", *_SUMMARY_KEYS]
    ),
    "RepertoireDeleted": _obj(
        {"player": {"type": "string"}, "color": _COLOR, "deleted": {"type": "boolean"}},
        ["player", "color", "deleted"],
    ),
}
