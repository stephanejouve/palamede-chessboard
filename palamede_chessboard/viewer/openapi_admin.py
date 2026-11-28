"""Annotations of the administration routes (#362), merged into :mod:`.openapi_routes`.

Kept apart so that module stays under the 400-line budget.
"""

from __future__ import annotations

_PLAYERS = "/api/admin/players"
_DISABLE = "/api/admin/players/{player_id}/disable"
_ENABLE = "/api/admin/players/{player_id}/enable"
_DELETE = "/api/admin/players/{player_id}/delete"
_REVOKE = "/api/admin/players/{player_id}/tokens/{token_id}/revoke"
_ACTIONS = [("post", path) for path in (_DISABLE, _ENABLE, _DELETE, _REVOKE)]

_PROOF = (
    "Corps `{recovery}` : le jeton de récupération de l'administrateur, redemandé à chaque "
    "action ; faux, 403, et après cinq par minute, 429. Réservé à la page du viewer "
    "(`Origin`), écrit au journal d'administration avant d'être fait (journal illisible : "
    "503) (#362)."
)

TOKEN_ROUTES = {("get", _PLAYERS), *_ACTIONS}

#: (summary, description, tag)
DOCS: dict[tuple[str, str], tuple[str, str, str]] = {
    ("get", _PLAYERS): (
        "Comptes (administration)",
        "Pour un administrateur seulement (drapeau posé par l'exploitant, 403 sinon) : tous les "
        "comptes sans empreinte de jeton, et `in_games` pour ceux qu'une partie nomme, qui ne "
        "peuvent être que désactivés (#362).",
        "joueurs",
    ),
    ("post", _DISABLE): (
        "Désactiver un compte",
        "Révoque tous les jetons du compte et le marque désactivé ; le nom reste. Pas sur son "
        "propre compte (409). " + _PROOF,
        "joueurs",
    ),
    ("post", _ENABLE): (
        "Réactiver un compte",
        "Lève la marque ; les jetons révoqués le restent, un nouveau s'émet à part. " + _PROOF,
        "joueurs",
    ),
    ("post", _DELETE): (
        "Supprimer un compte",
        "Supprime un compte qu'aucune partie ne nomme (sinon 409) et libère son nom. Pas sur "
        "son propre compte (409). " + _PROOF,
        "joueurs",
    ),
    ("post", _REVOKE): (
        "Révoquer le jeton d'un compte",
        "Révoque un jeton du compte ; un jeton qu'il n'a pas : 404. " + _PROOF,
        "joueurs",
    ),
}

OK_SCHEMAS = {("get", _PLAYERS): "AdminPlayers"} | {route: "AdminAction" for route in _ACTIONS}

EXTRA_ERRORS = {
    ("post", _DISABLE): ["404", "409", "422", "429"],
    ("post", _ENABLE): ["404", "422", "429"],
    ("post", _DELETE): ["404", "409", "422", "429"],
    ("post", _REVOKE): ["404", "422", "429"],
}
