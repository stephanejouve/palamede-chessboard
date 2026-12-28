"""OpenAPI annotations of the hardware status routes (#147 step 5, #298, #396)."""

from __future__ import annotations

from palamede_chessboard.viewer.openapi_schemas import _obj

_PATH = "/api/hardware/status"

TOKEN_ROUTES = {("get", _PATH), ("post", _PATH)}

#: (summary, description, tag)
DOCS: dict[tuple[str, str], tuple[str, str, str]] = {
    ("post", _PATH): (
        "Remonter l'état matériel du plateau",
        "Permet à l'app Tablier (Chessnut) ou au navigateur de remonter l'état de connexion "
        "et de synchronisation (`synced`, `desynced`, `disconnected`) avec la FEN observée. "
        "Stocké en mémoire par joueur avec expiration automatique (TTL 15 s). Zéro PII.",
        "Tablier",
    ),
    ("get", _PATH): (
        "Lire l'état matériel courant",
        "Retourne l'état matériel actif du joueur du jeton (`chessnut`, `chessconnect` ou "
        "`mouse` par défaut après expiration du TTL de 15 s).",
        "Tablier",
    ),
}

OK_SCHEMAS = {("post", _PATH): "HardwareStatus", ("get", _PATH): "HardwareStatus"}

EXTRA_ERRORS = {("post", _PATH): ["422"]}

NO_403 = {("get", _PATH)}

SCHEMAS: dict[str, dict] = {
    "HardwareStatus": _obj(
        {
            "source": {"type": "string", "enum": ["chessnut", "chessconnect", "mouse"]},
            "sync": {"type": "string", "enum": ["synced", "desynced", "disconnected"]},
            "fen": {"anyOf": [{"type": "string"}, {"type": "null"}]},
            "active": {"type": "boolean"},
            "ttl_seconds": {"type": "integer"},
        },
        ["source", "sync", "fen", "active", "ttl_seconds"],
        "État matériel unifié du joueur du jeton, sans PII (#147 étape 5).",
    ),
}
