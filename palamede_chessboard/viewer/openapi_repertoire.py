"""OpenAPI annotations of the repertoire routes (#373), merged by :mod:`.openapi_routes`."""

from __future__ import annotations

from palamede_chessboard.viewer.openapi_schemas import _obj, ref

_ALL = "/api/me/repertoire"
_ONE = "/api/me/repertoire/{color}"
_MERGE = "/api/me/repertoire/{color}/merge"
_REVIEW = "/api/me/repertoire/{color}/review"
_STEP = "/api/me/repertoire/{color}/review/step"
_TREE = "/api/me/repertoire/{color}/tree"
_CHAPTERS = "/api/me/repertoire/{color}/chapters"
_EXPLAIN = "/api/me/repertoire/{color}/explain"
_TAG = "joueurs"
_VERSION = (
    "`If-Match` : la version lue (l'`ETag` de la lecture). Sans elle, 428 quand la couleur "
    "existe déjà ; périmée (autre appareil passé entre-temps), 412. "
)

TOKEN_ROUTES = {
    ("get", _ALL),
    ("get", _ONE),
    ("put", _ONE),
    ("delete", _ONE),
    ("post", _MERGE),
    ("get", _REVIEW),
    ("post", _STEP),
    ("get", _TREE),
    ("get", _CHAPTERS),
    ("get", _EXPLAIN),
}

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
        "Corps `{pgn, max_ply?}` : au moins un coup ; sinon 422 et rien n'est écrit. Plusieurs "
        "chapitres (export d'étude Lichess) sont fusionnés en un seul arbre à variantes, rangé "
        "comme une partie PGN ; un chapitre refusé (illisible, variante non classique) refuse "
        "tout, un chapitre sans coup est ignoré même avec une FEN. Un chapitre partant d'une FEN "
        "est greffé sur la position qu'elle nomme ; s'il n'en rejoint aucune, il est ignoré et "
        "nommé dans `imported.unattached`. Les coups au-delà de `max_ply` demi-coups (30 par "
        "défaut) sont coupés (`imported.truncated`) ; les balises `[%clk]`, `[%eval]`, `[%emt]` "
        "sont retirées des commentaires, flèches et cases gardées. " + _VERSION,
        _TAG,
    ),
    ("post", _MERGE): (
        "Ajouter à une couleur de mon répertoire",
        "Corps `{pgn}`, un ou plusieurs chapitres : ils sont greffés sur l'arbre déjà rangé au "
        "lieu de le remplacer, un coup déjà présent n'est pas répété. Le répertoire se construit "
        "ainsi par morceaux ; la révision garde sa progression, tenue par position. Mêmes refus "
        "que l'import (422, rien n'est écrit). `imported.added` : positions nouvelles. Créer la "
        "couleur ne demande pas de version ; y ajouter, oui. " + _VERSION,
        _TAG,
    ),
    ("delete", _ONE): (
        "Supprimer une couleur de mon répertoire",
        "404 si la couleur est vide ; la révision de la couleur part avec. " + _VERSION,
        _TAG,
    ),
    ("get", _REVIEW): (
        "File de révision d'une couleur",
        "Les positions où c'est au joueur de jouer, par état : `new` (jamais vues), `due` "
        "(à revoir aujourd'hui), `waiting` (prochaine échéance plus tard), `mastered` (3 "
        "réussites des jours différents, hors file). `up_to_date` : rien de dû ni de neuf. "
        "Les transpositions comptent pour une seule position. 404 sans répertoire.",
        _TAG,
    ),
    ("post", _STEP): (
        "Une étape de révision",
        "Corps `{moves, move}` : `moves`, les coups joués depuis le départ (UCI ou SAN), chacun "
        "prévu par le répertoire ; `move`, le coup tenté quand c'est au joueur, `null` pour "
        "recevoir la réponse adverse. Le serveur juge (`judged` : juste ou non, coups attendus, "
        "effet sur la série), donne le coup avec lequel la ligne continue (`played`), joue la "
        "réponse adverse (`reply`, vers la position due la plus proche), dit si la ligne est "
        "finie (`end`) et la nomme (`opening` : code ECO et nom de la dernière position connue "
        "de la table d'ouvertures Lichess). Sur un raté, la page montre un instant la position atteinte (`judged.tried`), "
        "la rétablit et le joueur rejoue (#399) ; le bon coup rejoué le même jour ne compte pas. "
        "Un raté revient le lendemain ; un coup illisible, illégal ou hors du "
        "chemin du répertoire est un 422 sans effet sur la révision.",
        _TAG,
    ),
    ("get", _TREE): (
        "Lire une couleur de mon répertoire",
        "L'arbre du répertoire rangé, pour le mode lecture du viewer (#407) : chaque coup avec "
        "la position atteinte (`fen`), son commentaire sans les balises `[%…]`, ses flèches et "
        "cases (`shapes`), le symbole de son annotation (`glyph`), le nom de la position dans la table "
        "d'ouvertures (`opening`, `null` si elle ne la connaît pas) et ses suites (`children`, la "
        "principale d'abord). `avoid` : un coup du camp du répertoire marqué `$2`, `$4` ou `$6`, "
        "gardé comme contre-exemple et jamais demandé en révision. Rien n'est jugé, la révision "
        "n'est pas touchée. Version dans l'en-tête `ETag`. 404 si la couleur est vide.",
        _TAG,
    ),
    ("get", _CHAPTERS): (
        "Les lignes d'une couleur de mon répertoire",
        "Pour le coach (#407) : chaque ligne du départ à une fin de ligne, ses coups numérotés, "
        "le commentaire où elle se termine (`end_comment` : le nom d'un chapitre d'étude, posé "
        "là à l'import), son nom d'ouverture (`opening`) et, parmi ses positions où c'est au joueur, combien sont `new`, `due`, "
        "`waiting`, `mastered` ; `review`, la file de la couleur. 200 lignes au plus "
        "(`truncated`). Jumeau de l'outil MCP `chess_list_repertoire_chapters`.",
        _TAG,
    ),
    ("get", _EXPLAIN): (
        "Ce que mon répertoire dit d'une position",
        "Paramètre `fen`. Pour le coach (#407) : les commentaires de la position, les coups qui "
        "la suivent (`role` : `repertoire`, `avoid` = contre-exemple du joueur, `reply`, `trap` "
        "= erreur adverse que la ligne punit), l'état de révision (`review`, `null` si la "
        "position n'est pas demandée), le nom d'ouverture (`opening`) et les structures de pions avec leurs plans types. Une "
        "position atteinte par plusieurs ordres de coups les réunit (`transpositions`) ; hors "
        "du répertoire, `in_repertoire` est faux et les structures restent. FEN illisible : 422. "
        "Jumeau de l'outil MCP `chess_explain_repertoire_position`.",
        _TAG,
    ),
}

OK_SCHEMAS = {
    ("get", _TREE): "RepertoireTree",
    ("get", _CHAPTERS): "RepertoireChapters",
    ("get", _EXPLAIN): "RepertoireExplain",
    ("get", _ALL): "Repertoire",
    ("put", _ONE): "RepertoireWritten",
    ("delete", _ONE): "RepertoireDeleted",
    ("post", _MERGE): "RepertoireWritten",
    ("get", _REVIEW): "RepertoireReview",
    ("post", _STEP): "RepertoireStep",
}

MEDIA_TYPES = {("get", _ONE): ("application/x-chess-pgn", {"type": "string"})}

EXTRA_ERRORS = {
    ("get", _ONE): ["404", "422"],
    ("put", _ONE): ["412", "422", "428"],
    ("delete", _ONE): ["404", "412", "422", "428"],
    ("post", _MERGE): ["412", "422", "428"],
    ("get", _REVIEW): ["404", "422"],
    ("post", _STEP): ["404", "422"],
    ("get", _TREE): ["404", "422"],
    ("get", _CHAPTERS): ["404", "422"],
    ("get", _EXPLAIN): ["404", "422"],
}

NO_403 = {
    ("get", _ALL),
    ("get", _ONE),
    ("get", _REVIEW),
    ("get", _TREE),
    ("get", _CHAPTERS),
    ("get", _EXPLAIN),
}

_COLOR = {"type": "string", "enum": ["white", "black"]}
_SUMMARY = {
    "color": _COLOR,
    "lines": {"type": "integer", "description": "feuilles de l'arbre : lignes à réviser"},
    "positions": {"type": "integer", "description": "coups rangés, variantes comprises"},
    "version": {"type": "string", "description": "à renvoyer en If-Match"},
    "updated": {"type": "string", "format": "date-time"},
}
_SUMMARY_KEYS = ["color", "lines", "positions", "version", "updated"]
_IMPORTED = _obj(
    {
        "chapters": {"type": "integer", "description": "parties lues dans le PGN envoyé"},
        "empty": {"type": "integer", "description": "chapitres sans coup, ignorés"},
        "duplicates": {
            "type": "integer",
            "description": "chapitres déjà contenus dans l'arbre, sans rien ajouter",
        },
        "added": {
            "type": "integer",
            "description": "ajout (POST …/merge) seulement : positions nouvelles dans l'arbre",
        },
        "truncated": {
            "type": "integer",
            "description": "demi-coups coupés au-delà de `max_ply` (parties modèles d'une étude)",
        },
        "unattached": {
            "type": "array",
            "items": {"type": "string"},
            "description": "chapitres partant d'une FEN qui ne rejoint aucune position, ignorés",
        },
    },
    ["chapters", "empty", "duplicates", "truncated", "unattached"],
)

_MOVE = _obj(
    {
        "uci": {"type": "string"},
        "san": {"type": "string"},
        "fen": {"type": "string", "description": "la position atteinte, à afficher"},
    },
    ["uci", "san", "fen"],
)
_JUDGED = _obj(
    {
        "right": {"type": "boolean"},
        "expected": {"type": "array", "items": {"type": "string"}, "description": "en SAN"},
        "outcome": {"type": "string", "enum": ["counted", "same_day", "mastered", "reset"]},
        "status": {"type": "string", "enum": ["new", "due", "waiting", "mastered"]},
        "streak": {"type": "integer"},
        "needed": {"type": "integer"},
        "tried": {
            "allOf": [_MOVE],
            "description": "le coup tenté et la position atteinte : montrée un instant sur un raté",
        },
    },
    ["right", "expected", "outcome", "status", "streak", "needed", "tried"],
)

_NODE_KEYS = ["san", "uci", "fen", "comment", "shapes", "glyph", "opening", "avoid", "children"]
_COUNTS = {k: {"type": "integer"} for k in ("positions", "new", "due", "waiting", "mastered")}
_LINE_KEYS = [
    "moves",
    "plies",
    "end_comment",
    "opening",
    "positions",
    "new",
    "due",
    "waiting",
    "mastered",
]
#: The ECO code and name of a position or a line (table Lichess, CC0) ; null where unknown.
_OPENING = {
    "anyOf": [
        _obj(
            {
                "eco": {"type": "string", "description": "« B12 »"},
                "name": {
                    "type": "string",
                    "description": "en anglais, tel que la table le donne : « Caro-Kann Defense: Advance Variation »",
                },
            },
            ["eco", "name"],
        ),
        {"type": "null"},
    ]
}
_STATUS = {"type": ["string", "null"], "enum": ["new", "due", "waiting", "mastered", None]}
_ROLE = {"type": "string", "enum": ["repertoire", "avoid", "reply", "trap"]}
_STRUCTURE = _obj(
    {
        "key": {"type": "string"},
        "name": {"type": "string"},
        "owner": _COLOR,
        "plans": _obj(
            {c: {"type": "array", "items": {"type": "string"}} for c in ("white", "black")},
            ["white", "black"],
        ),
    },
    ["key", "name", "owner", "plans"],
)

SCHEMAS: dict[str, dict] = {
    "RepertoireChapters": _obj(
        {
            "color": _COLOR,
            "review": _obj(
                {
                    "color": _COLOR,
                    "version": {"type": "string"},
                    "positions": {"type": "integer"},
                    **{k: {"type": "integer"} for k in ("new", "due", "waiting", "mastered")},
                    "up_to_date": {"type": "boolean"},
                    "next_due": {"type": ["string", "null"], "format": "date"},
                },
                [
                    "color",
                    "version",
                    "positions",
                    "new",
                    "due",
                    "waiting",
                    "mastered",
                    "up_to_date",
                    "next_due",
                ],
            ),
            "lines": {
                "type": "array",
                "items": _obj(
                    {
                        "moves": {"type": "string", "description": "« 1. e4 c6 2. d4 d5 … »"},
                        "plies": {"type": "integer"},
                        "end_comment": {"type": "string"},
                        "opening": _OPENING,
                        **_COUNTS,
                    },
                    _LINE_KEYS,
                ),
            },
            "truncated": {"type": "boolean"},
        },
        ["color", "review", "lines", "truncated"],
    ),
    "RepertoireExplain": _obj(
        {
            "color": _COLOR,
            "fen": {"type": "string"},
            "in_repertoire": {"type": "boolean"},
            "transpositions": {"type": "integer"},
            "player_to_move": {"type": "boolean"},
            "comments": {"type": "array", "items": {"type": "string"}},
            "moves": {
                "type": "array",
                "items": _obj(
                    {
                        "san": {"type": "string"},
                        "uci": {"type": "string"},
                        "glyph": {"type": "string"},
                        "role": _ROLE,
                        "comment": {"type": "string"},
                    },
                    ["san", "uci", "glyph", "role", "comment"],
                ),
            },
            "review": _STATUS,
            "opening": _OPENING,
            "structures": {"type": "array", "items": _STRUCTURE},
        },
        [
            "color",
            "fen",
            "in_repertoire",
            "transpositions",
            "player_to_move",
            "comments",
            "moves",
            "review",
            "opening",
            "structures",
        ],
    ),
    "RepertoireNode": _obj(
        {
            "san": {"type": "string"},
            "uci": {"type": "string"},
            "fen": {"type": "string", "description": "la position après le coup"},
            "comment": {"type": "string", "description": "sans les balises `[%…]`"},
            "shapes": {"type": "array", "items": ref("Shape")},
            "glyph": {"type": "string", "description": "`!`, `?`, `!!`, `??`, `!?`, `?!` ou vide"},
            "opening": _OPENING,
            "avoid": {"type": "boolean", "description": "contre-exemple du camp du répertoire"},
            "children": {"type": "array", "items": ref("RepertoireNode")},
        },
        _NODE_KEYS,
    ),
    "RepertoireTree": _obj(
        {
            "color": _COLOR,
            "version": {"type": "string"},
            "tree": _obj(
                {
                    "fen": {"type": "string", "description": "la position de départ"},
                    "comment": {"type": "string"},
                    "shapes": {"type": "array", "items": ref("Shape")},
                    "opening": _OPENING,
                    "children": {"type": "array", "items": ref("RepertoireNode")},
                },
                ["fen", "comment", "shapes", "opening", "children"],
            ),
        },
        ["color", "version", "tree"],
    ),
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
        {"player": {"type": "string"}, **_SUMMARY, "imported": _IMPORTED},
        ["player", *_SUMMARY_KEYS, "imported"],
    ),
    "RepertoireReview": _obj(
        {
            "player": {"type": "string"},
            "color": _COLOR,
            "version": {"type": "string", "description": "version du répertoire révisé"},
            "positions": {"type": "integer", "description": "positions où c'est au joueur"},
            **{k: {"type": "integer"} for k in ("new", "due", "waiting", "mastered")},
            "up_to_date": {"type": "boolean"},
            "next_due": {"type": ["string", "null"], "format": "date"},
        },
        [
            "player",
            "color",
            "version",
            "positions",
            "new",
            "due",
            "waiting",
            "mastered",
            "up_to_date",
            "next_due",
        ],
    ),
    "RepertoireStep": _obj(
        {
            "judged": {"anyOf": [_JUDGED, {"type": "null"}]},
            "played": {"anyOf": [_MOVE, {"type": "null"}]},
            "reply": {"anyOf": [_MOVE, {"type": "null"}]},
            "end": {"type": "boolean", "description": "plus rien à demander sur cette ligne"},
            "opening": {
                **_OPENING,
                "description": "le nom de la ligne une fois `played` et `reply` joués",
            },
        },
        ["judged", "played", "reply", "end", "opening"],
    ),
    "RepertoireDeleted": _obj(
        {"player": {"type": "string"}, "color": _COLOR, "deleted": {"type": "boolean"}},
        ["player", "color", "deleted"],
    ),
}
