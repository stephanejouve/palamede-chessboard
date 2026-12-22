"""OpenAPI annotations of the account routes (#351) : who am I, session,
sign-up, tokens, recovery and the pairing of a board. Merged by
:mod:`.openapi_routes`, like the admin, repertoire and import ones.
"""

from __future__ import annotations

TOKEN_ROUTES = {
    ("get", "/api/me"),
    ("get", "/api/me/tokens"),
    ("delete", "/api/me/tokens/{token_id}"),
}

#: (summary, description, tag)
DOCS: dict[tuple[str, str], tuple[str, str, str]] = {
    ("get", "/api/me"): (
        "Qui suis-je",
        "`{player, kind}` du jeton, sans partie. Utilisé par le Tablier pour se lancer sans `--game`.",
        "joueurs",
    ),
    ("get", "/api/me/tokens"): (
        "Mes jetons",
        "Les jetons du joueur du jeton : numéro, libellé, classe, dates et révocation, celui de "
        "la requête marqué `current`. Jamais le secret ni son empreinte (#351).",
        "joueurs",
    ),
    ("delete", "/api/me/tokens/{token_id}"): (
        "Révoquer un de mes jetons",
        "Révoque un jeton du joueur du jeton, avec effet immédiat. Le jeton d'un autre joueur "
        "répond 404, comme un numéro inconnu (#351). Le dernier jeton du compte (hors "
        "invitations) répond 409 avec un avertissement tant que `?confirm_last=true` n'est pas "
        "donné : sans lui, le compte ne s'ouvre plus qu'avec un jeton de l'exploitant (#362).",
        "joueurs",
    ),
    ("post", "/api/session"): (
        "Ouvrir une session de navigateur",
        "Échange le jeton collé (corps `{token}`, classes du compte ou `recovery`) contre un "
        "nouveau jeton `browser`, posé dans le cookie `palamede_session` (HttpOnly, Secure, "
        "SameSite=Lax). Réservé à la page du viewer (`Origin`) ; 10 essais par minute et par "
        "adresse (#351).",
        "joueurs",
    ),
    ("post", "/api/device/code"): (
        "Demander un code d'appairage",
        "L'échiquier demande à être appairé (corps `{device_name}`, sans jeton) : `device_code` "
        "secret, `user_code` court à afficher (`XXXX-XXXX`, sans 0/O ni 1/I), "
        "`verification_uri`, `expires_in` (600 s) et `interval` (5 s), comme RFC 8628. "
        "10 demandes par minute et par adresse (#351, #227).",
        "joueurs",
    ),
    ("post", "/api/device/token"): (
        "Relever le jeton d'appairage",
        "L'échiquier interroge avec son `device_code`. 400 `{error}` : "
        "`authorization_pending`, `slow_down` (trop tôt : l'intervalle grandit de 5 s), "
        "`access_denied` (refusé) ou `expired_token` (expiré, déjà servi ou inconnu). "
        "Après le oui du joueur, le jeton `device` une seule fois. 60 relevés par minute et par "
        "adresse (#351, #227).",
        "joueurs",
    ),
    ("post", "/api/device/lookup"): (
        "Voir l'échiquier d'un code",
        "Pour le joueur connecté (jeton `api` ou `browser`, jamais `device`) : le nom annoncé "
        "par l'échiquier et l'heure de sa demande, à vérifier avant d'autoriser. Code faux : "
        "404 ; cinq par minute et par compte, puis 429 (#351).",
        "joueurs",
    ),
    ("post", "/api/device/approve"): (
        "Autoriser ou refuser un échiquier",
        "Le oui (`accept: true`) ou le non du joueur ; le code ne sert qu'une fois. Mêmes jetons "
        "et même limite que la consultation (#351).",
        "joueurs",
    ),
    ("post", "/api/me/recovery"): (
        "Mon jeton de récupération",
        "Délivre un nouveau jeton `recovery` au joueur du jeton (`api` ou `browser` seulement), "
        "**une seule fois**, et révoque le précédent dans la même écriture. La page le propose "
        "juste après l'inscription ; il sert aussi à remplacer un jeton perdu (#351).",
        "joueurs",
    ),
    ("post", "/api/players"): (
        "S'inscrire",
        "Crée un compte de joueur humain (corps `{player_id, display_name, recovery}`) et pose "
        "son jeton `browser` dans le cookie de session. Sauf refus (`recovery: false`), "
        "renvoie **une seule fois** un jeton `recovery`, qui ne sait qu'ouvrir une session. "
        "Un nom déjà pris (compte, en-têtes des parties, préférences, agents) répond 409 "
        "« Nom indisponible », quelle qu'en soit la raison. Réservé à la page du viewer "
        "(`Origin`) ; 5 inscriptions par heure et par adresse, 30 en tout (#351).",
        "joueurs",
    ),
    ("post", "/api/session/logout"): (
        "Se déconnecter",
        "Expire le cookie de session. Le jeton reste valide côté serveur ; le révoquer est un "
        "geste à part (#351).",
        "joueurs",
    ),
}

OK_SCHEMAS = {
    ("get", "/api/me"): "Me",
    ("get", "/api/me/tokens"): "MyTokens",
    ("delete", "/api/me/tokens/{token_id}"): "RevokedToken",
    ("post", "/api/session"): "Me",
    ("post", "/api/session/logout"): "SignedOut",
    ("post", "/api/players"): "SignedUp",
    ("post", "/api/me/recovery"): "RecoveryToken",
    ("post", "/api/device/code"): "DeviceCode",
    ("post", "/api/device/token"): "DeviceToken",
    ("post", "/api/device/lookup"): "PairingRequest",
    ("post", "/api/device/approve"): "PairingAnswer",
}

#: Error codes read in the handlers, on top of 401/403/503 for the token routes.
EXTRA_ERRORS = {
    ("delete", "/api/me/tokens/{token_id}"): ["404", "409"],
    ("post", "/api/session"): ["401", "403", "422", "429", "503"],
    ("post", "/api/session/logout"): ["403"],
    ("post", "/api/players"): ["400", "403", "409", "422", "429", "503"],
    ("post", "/api/device/code"): ["422", "429", "503"],
    ("post", "/api/device/token"): ["400", "422", "429", "503"],
    ("post", "/api/device/lookup"): ["404", "422", "429"],
    ("post", "/api/device/approve"): ["404", "422", "429"],
}

#: Reads only : they never answer 403 (see :data:`.openapi_routes.NO_403`).
NO_403 = {("get", "/api/me"), ("get", "/api/me/tokens")}
