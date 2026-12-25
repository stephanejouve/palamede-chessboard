"""OpenAPI annotations of the coach's board shapes (#395), merged by :mod:`.openapi_routes`."""

from __future__ import annotations

from palamede_chessboard.viewer.openapi_schemas import _obj, ref

_PATH = "/api/annotations"
_TAG = "analyse"

TOKEN_ROUTES = {("post", _PATH), ("delete", _PATH)}

#: (summary, description, tag)
DOCS: dict[tuple[str, str], tuple[str, str, str]] = {
    ("get", _PATH): (
        "Lire les formes du coach",
        "Flèches et cases colorées posées sur la partie, par demi-coup, hors PGN (#395). Le "
        "viewer les dessine avec celles des commentaires du PGN.",
        _TAG,
    ),
    ("post", _PATH): (
        "Poser des formes sur un demi-coup",
        "Corps `{ply, shapes}` : remplace les formes du demi-coup `ply` ; une liste vide les "
        "retire. Forme : `{orig, dest?, brush}` (cases a1…h8, pinceaux green, red, yellow, "
        "blue), 64 au plus. Le PGN n'est jamais modifié. Jeton d'un joueur, de l'arbitre ou "
        "d'un spectateur déclaré de la partie, comme pour un commentaire.",
        _TAG,
    ),
    ("delete", _PATH): (
        "Effacer les formes",
        "Celles du demi-coup `ply`, ou toutes sans `ply`. Mêmes droits que pour les poser.",
        _TAG,
    ),
}

OK_SCHEMAS = {
    ("get", _PATH): "Annotations",
    ("post", _PATH): "Annotations",
    ("delete", _PATH): "Annotations",
}

EXTRA_ERRORS = {
    ("get", _PATH): ["400"],
    ("post", _PATH): ["400", "404", "422"],
    ("delete", _PATH): ["400", "404"],
}

NO_403 = {("get", _PATH)}

SCHEMAS: dict[str, dict] = {
    "Annotations": _obj(
        {
            "game_id": {"type": "string"},
            "annotations": {
                "type": "object",
                "additionalProperties": {"type": "array", "items": ref("Shape")},
                "description": "par demi-coup (clé = ply), les formes posées",
            },
        },
        ["game_id", "annotations"],
    ),
}
