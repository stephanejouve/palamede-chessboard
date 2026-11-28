"""Per-route annotations of the viewer's API (#264) : token, summaries,
success schemas, media types and error codes read in the handlers.

Assembled by :mod:`palamede_chessboard.viewer.openapi_doc`.
"""

from __future__ import annotations

SERVER = "https://chess.alliancejr.eu"

DESCRIPTION = (
    "API HTTP du viewer palamède, servie sur chess.alliancejr.eu. Générée depuis le code "
    "(FastAPI, `build_app().openapi()`), puis annotée par "
    "`palamede_chessboard/viewer/openapi_doc.py` : authentification, codes d'erreur, formes "
    "des réponses et types de contenu.\n\n"
    "**Authentification** : `Authorization: Bearer plm_…`, jeton d'un joueur du registre, ou, "
    "dans le navigateur, le cookie de session `palamede_session` posé par `POST /api/session`. "
    "Le Bearer l'emporte quand les deux sont là. Une écriture authentifiée par le cookie qui ne "
    "vient pas de la page du viewer (`Origin`) reçoit 403. "
    "Les lectures (parties, positions, horloge, flux) sont publiques ; les actions d'un joueur "
    "exigent son jeton. Sans jeton ou avec un jeton inconnu : 401, la même réponse quelle que "
    "soit la raison (absent, révoqué, inconnu). Jeton valide mais pas le bon joueur : 403. "
    "Registre ou données illisibles : 503.\n\n"
    '**Erreurs** : corps `{"detail": "…"}`, message en français.\n\n'
    "**Hors périmètre** : le serveur MCP (`/mcp`, outils `chess_*`, `/healthz`), qui n'est pas "
    "une API REST, et les fichiers statiques (`/assets`, `/vendor`, favicon)."
)

TAGS = ["parties", "cours", "Tablier", "coach", "joueurs", "analyse", "rendu", "viewer"]

TOKEN_ROUTES = {
    ("post", "/api/commentary"),
    ("post", "/api/games"),
    ("post", "/api/lessons"),
    ("post", "/api/games/{game_id}/move"),
    ("post", "/api/games/{game_id}/resign"),
    ("post", "/api/games/{game_id}/draw/offer"),
    ("post", "/api/games/{game_id}/draw/accept"),
    ("post", "/api/games/{game_id}/draw/decline"),
    ("post", "/api/games/{game_id}/clock/start"),
    ("post", "/api/games/{game_id}/clock/off"),
    ("get", "/api/games/{game_id}/seat"),
    ("post", "/api/games/{game_id}/board"),
    ("post", "/api/games/{game_id}/synced"),
    ("get", "/api/me"),
    ("get", "/api/me/tokens"),
    ("delete", "/api/me/tokens/{token_id}"),
    ("get", "/api/coach/exercises"),
    ("post", "/api/coach/exercises/{exercise_id}/start"),
    ("post", "/api/coach/exercises/{exercise_id}/answer"),
    ("get", "/api/coach/progress"),
    ("get", "/api/coach/reports/{game_id}"),
    ("get", "/api/admin/players"),
    ("post", "/api/admin/players/{player_id}/disable"),
    ("post", "/api/admin/players/{player_id}/enable"),
    ("post", "/api/admin/players/{player_id}/delete"),
    ("post", "/api/admin/players/{player_id}/tokens/{token_id}/revoke"),
}

_ADMIN_PROOF = (
    "Corps `{recovery}` : le jeton de récupération de l'administrateur, redemandé à chaque "
    "action ; faux, 403, et après cinq par minute, 429. Réservé à la page du viewer "
    "(`Origin`), écrit au journal d'administration avant d'être fait (journal illisible : "
    "503) (#362)."
)

#: (summary, description, tag)
DOCS: dict[tuple[str, str], tuple[str, str, str]] = {
    ("get", "/"): (
        "Page du viewer",
        "Page HTML de l'échiquier, avec sa Content-Security-Policy.",
        "viewer",
    ),
    ("get", "/appairer"): (
        "Appairer un échiquier",
        "Page HTML où le joueur connecté saisit le code affiché par un échiquier, vérifie le nom "
        "annoncé et l'heure de la demande, puis autorise ou refuse (#351). Le code n'est jamais "
        "lu dans l'adresse de la page.",
        "viewer",
    ),
    ("get", "/api/health"): ("Santé", 'Répond `{"status": "ok"}`.', "viewer"),
    ("get", "/api/games"): (
        "Liste des parties",
        "Toutes les parties en cours, puis une page des parties finies, triées par date de "
        "modification. `q` cherche dans l'identifiant et les joueurs, `player` filtre sur un "
        "joueur (« mes parties »), `exercises=false` masque les parties non classées. 304 si le "
        "dossier n'a pas changé (ETag).",
        "parties",
    ),
    ("post", "/api/games"): (
        "Ouvrir une partie",
        "Partie non classée ouverte par le joueur du jeton, contre un agent ou un bot (`bot-*`, "
        "pour un créateur humain seulement). 5 parties en cours au plus par créateur (429 au-delà).",
        "parties",
    ),
    ("post", "/api/lessons"): (
        "Ouvrir un cours",
        "Cours entre deux joueurs du registre (#323) : identifiant donné par le serveur, "
        '`cours.<thème>.<blancs>-<noirs>.<AAAAMMJJ>-<NN>`, en-tête `[Mode "cours"]`, sans '
        "pendule, non classé. La même opération que l'outil MCP `chess_create_lesson`, avec les "
        "mêmes refus (422). Le joueur du jeton doit être l'un des deux (403 sinon).",
        "cours",
    ),
    ("get", "/api/raw"): ("PGN brut", "Le PGN complet de la partie.", "parties"),
    ("post", "/api/games/{game_id}/move"): (
        "Jouer un coup",
        "Coup en `san` ou en `uci` (`e7e8q` pour une promotion). Le joueur du jeton doit avoir le "
        "trait. `by` sert seulement à l'audit. 409 : partie terminée, pendule non lancée, ou temps "
        "écoulé (la partie finit alors au temps, le coup n'est pas joué).",
        "parties",
    ),
    ("post", "/api/games/{game_id}/resign"): (
        "Abandonner",
        "Abandon du camp du joueur du jeton. 409 si la partie est déjà finie.",
        "parties",
    ),
    ("post", "/api/games/{game_id}/draw/offer"): (
        "Proposer la nulle",
        "Offre du camp du joueur du jeton, portée par le flux. 409 si la partie est finie "
        "ou si l'adversaire a déjà une offre en cours.",
        "parties",
    ),
    ("post", "/api/games/{game_id}/draw/accept"): (
        "Accepter la nulle",
        "Termine la partie sur 1/2-1/2. 409 sans offre de l'adversaire.",
        "parties",
    ),
    ("post", "/api/games/{game_id}/draw/decline"): (
        "Refuser la nulle",
        "Retire l'offre, la partie continue. 409 sans offre de l'adversaire.",
        "parties",
    ),
    ("post", "/api/games/{game_id}/clock/start"): (
        "Lancer la pendule",
        "La touche « Lancer la pendule », geste de l'arbitre (FIDE 6.2.1, #330) : tout joueur "
        "de la partie, quel que soit son camp. Elle part pour les Blancs avant le premier coup, "
        "et aucun coup n'est accepté avant (sauf tablier.*, dont le premier coup la lance "
        "encore, #335). Déjà lancée : inchangée. 409 si la partie est finie, sans pendule "
        "ou coupée.",
        "parties",
    ),
    ("post", "/api/games/{game_id}/clock/off"): (
        "Couper la pendule",
        "La partie se joue sans pendule, définitivement ; off_by dit à l'adversaire qui l'a "
        "décidé. 409 après le premier coup, pendule lancée, partie finie, sans pendule "
        "ou tablier.*.",
        "parties",
    ),
    ("get", "/api/games/{game_id}/seat"): (
        "Place du jeton",
        "Le joueur du jeton et son ou ses camps dans la partie, sans rien jouer. Utilisé par le "
        "Tablier au lancement.",
        "parties",
    ),
    ("post", "/api/games/{game_id}/board"): (
        "Déclarer un échiquier physique",
        "Le pont du Tablier joue sur un eBoard (`board: true`), ou plus (`false`). Réservé à un "
        "joueur humain (#164).",
        "Tablier",
    ),
    ("post", "/api/games/{game_id}/synced"): (
        "Échiquier synchronisé",
        "L'eBoard montre ce placement (`fen`). La pendule du joueur repart quand l'échiquier "
        "correspond à la position du serveur (#164).",
        "Tablier",
    ),
    ("get", "/api/piece.svg"): ("Pièce en SVG", "Une pièce seule, cache immuable.", "rendu"),
    ("get", "/api/board.svg"): (
        "Échiquier en SVG",
        "L'échiquier d'une partie au demi-coup `ply` (0 : position de départ de la partie).",
        "rendu",
    ),
    ("get", "/api/positions"): (
        "Positions de la partie",
        "Toutes les positions de la partie, une par demi-coup. GET conditionnel : ETag et 304.",
        "parties",
    ),
    ("get", "/api/clock"): (
        "Pendule",
        "État de la pendule. Lue avec le jeton d'un joueur ou de l'arbitre, elle termine aussi "
        "une partie au temps (#135).",
        "parties",
    ),
    ("get", "/api/engine/live"): (
        "Analyse moteur",
        "Évaluation de la position courante (ou de `fen`) à la profondeur `depth`. Le garde-fou "
        "moteur (#206) refuse avec 403 une partie en cours, **quel que soit** `viewer` : le rôle "
        "est déclaré par le client et seulement comparé à la liste des rôles (400 sinon), et toute position par laquelle est passée une partie en "
        "cours, symétrique compris. `viewer` sert seulement au journal du moteur.",
        "analyse",
    ),
    ("get", "/api/games/{game_id}/stream"): (
        "Flux temps réel (SSE)",
        "Server-Sent Events : un instantané JSON sur une ligne `data:` à chaque changement du "
        "PGN, un commentaire SSE toutes les 15 s, et un événement d'erreur `GAME_NOT_FOUND` "
        "si la partie disparaît.",
        "parties",
    ),
    ("get", "/api/commentary"): (
        "Lire les commentaires",
        "Commentaires de la partie, éventuellement d'un demi-coup.",
        "analyse",
    ),
    ("post", "/api/commentary"): (
        "Ajouter un commentaire",
        "Commentaire sur un demi-coup (`ply`, `source`, `text`). Jeton d'un joueur, de "
        "l'arbitre ou d'un spectateur déclaré de la partie.",
        "analyse",
    ),
    ("get", "/api/elo"): ("Classement Elo", "Le classement Elo courant.", "joueurs"),
    ("get", "/api/me"): (
        "Qui suis-je",
        "`{player, kind}` du jeton, sans partie. Utilisé par le Tablier pour se lancer sans `--game`.",
        "joueurs",
    ),
    ("get", "/api/coach/exercises"): (
        "Mes exercices",
        "Les exercices du joueur du jeton, sans leur solution tant qu'ils ne sont pas résolus.",
        "coach",
    ),
    ("post", "/api/coach/exercises/{exercise_id}/start"): (
        "Commencer un exercice",
        "Ouvre une partie sur la position de l'exercice, pour le joueur du jeton.",
        "coach",
    ),
    ("post", "/api/coach/exercises/{exercise_id}/answer"): (
        "Répondre à un exercice",
        "Réponse en cases (`squares`, 16 au plus), pour un exercice de type `attacked`.",
        "coach",
    ),
    ("get", "/api/coach/progress"): (
        "Ma progression",
        "Compteurs par motif, suggestion, file d'attente et rappel du joueur du jeton.",
        "coach",
    ),
    ("get", "/api/coach/reports/{game_id}"): (
        "Rapport de partie",
        "Le rapport du coach. Réservé aux joueurs et à l'arbitre de la partie.",
        "coach",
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
    ("get", "/api/admin/players"): (
        "Comptes (administration)",
        "Pour un administrateur seulement (drapeau posé par l'exploitant, 403 sinon) : tous les "
        "comptes sans empreinte de jeton, et `in_games` pour ceux qu'une partie nomme, qui ne "
        "peuvent être que désactivés (#362).",
        "joueurs",
    ),
    ("post", "/api/admin/players/{player_id}/disable"): (
        "Désactiver un compte",
        "Révoque tous les jetons du compte et le marque désactivé ; le nom reste. Pas sur son "
        "propre compte (409). " + _ADMIN_PROOF,
        "joueurs",
    ),
    ("post", "/api/admin/players/{player_id}/enable"): (
        "Réactiver un compte",
        "Lève la marque ; les jetons révoqués le restent, un nouveau s'émet à part. "
        + _ADMIN_PROOF,
        "joueurs",
    ),
    ("post", "/api/admin/players/{player_id}/delete"): (
        "Supprimer un compte",
        "Supprime un compte qu'aucune partie ne nomme (sinon 409) et libère son nom. Pas sur "
        "son propre compte (409). " + _ADMIN_PROOF,
        "joueurs",
    ),
    ("post", "/api/admin/players/{player_id}/tokens/{token_id}/revoke"): (
        "Révoquer le jeton d'un compte",
        "Révoque un jeton du compte ; un jeton qu'il n'a pas : 404. " + _ADMIN_PROOF,
        "joueurs",
    ),
}

#: Success response schema of the JSON routes.
OK_SCHEMAS = {
    ("get", "/api/games"): "GamesList",
    ("post", "/api/games"): "CreatedGame",
    ("post", "/api/lessons"): "CreatedLesson",
    ("get", "/api/clock"): "ClockResponse",
    ("get", "/api/positions"): "PositionsResponse",
    ("get", "/api/coach/exercises"): "ExercisesResponse",
    ("post", "/api/coach/exercises/{exercise_id}/start"): "ExerciseStartResponse",
    ("post", "/api/coach/exercises/{exercise_id}/answer"): "ExerciseAnswerResponse",
    ("get", "/api/coach/progress"): "Progress",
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
    ("get", "/api/games/{game_id}/seat"): "Seat",
    ("get", "/api/admin/players"): "AdminPlayers",
    ("post", "/api/admin/players/{player_id}/disable"): "AdminAction",
    ("post", "/api/admin/players/{player_id}/enable"): "AdminAction",
    ("post", "/api/admin/players/{player_id}/delete"): "AdminAction",
    ("post", "/api/admin/players/{player_id}/tokens/{token_id}/revoke"): "AdminAction",
}

#: Routes whose success is not JSON.
MEDIA_TYPES = {
    ("get", "/"): ("text/html", {"type": "string"}),
    ("get", "/appairer"): ("text/html", {"type": "string"}),
    ("get", "/api/piece.svg"): ("image/svg+xml", {"type": "string"}),
    ("get", "/api/board.svg"): ("image/svg+xml", {"type": "string"}),
    ("get", "/api/games/{game_id}/stream"): ("text/event-stream", {"type": "string"}),
}

ERRORS = {
    "400": "Requête invalide (identifiant, coup ou paramètre incohérent)",
    "401": "Jeton absent, révoqué ou inconnu",
    "403": "Jeton valide, mais pas autorisé pour cette action",
    "404": "Partie ou ressource introuvable",
    "409": "Conflit avec l'état de la partie ou de l'exercice",
    "422": "Corps ou paramètre refusé",
    "429": "Trop de parties en cours pour ce créateur",
    "503": "Registre, données ou moteur indisponibles côté serveur",
}

#: Error codes read in the handlers, on top of 401/403/503 for the token routes.
EXTRA_ERRORS = {
    ("post", "/api/games"): ["400", "422", "429"],
    ("post", "/api/lessons"): ["422"],
    ("post", "/api/games/{game_id}/move"): ["400", "404", "409", "422"],
    ("post", "/api/games/{game_id}/resign"): ["404", "409"],
    ("post", "/api/games/{game_id}/draw/offer"): ["404", "409"],
    ("post", "/api/games/{game_id}/draw/accept"): ["404", "409"],
    ("post", "/api/games/{game_id}/draw/decline"): ["404", "409"],
    ("post", "/api/games/{game_id}/clock/start"): ["404", "409"],
    ("post", "/api/games/{game_id}/clock/off"): ["404", "409"],
    ("get", "/api/games/{game_id}/seat"): ["404"],
    ("post", "/api/games/{game_id}/board"): ["404"],
    ("post", "/api/games/{game_id}/synced"): ["404"],
    ("get", "/api/raw"): ["404"],
    ("get", "/api/piece.svg"): ["400"],
    ("get", "/api/board.svg"): ["404"],
    ("get", "/api/positions"): ["400", "404"],
    ("get", "/api/clock"): ["400"],
    ("get", "/api/engine/live"): ["400", "403", "404", "503"],
    ("get", "/api/coach/exercises"): ["422"],
    ("post", "/api/coach/exercises/{exercise_id}/start"): ["404", "409"],
    ("post", "/api/coach/exercises/{exercise_id}/answer"): ["404", "409", "422"],
    ("get", "/api/coach/reports/{game_id}"): ["400", "404"],
    ("delete", "/api/me/tokens/{token_id}"): ["404", "409"],
    ("post", "/api/session"): ["401", "403", "422", "429", "503"],
    ("post", "/api/session/logout"): ["403"],
    ("post", "/api/players"): ["400", "403", "409", "422", "429", "503"],
    ("post", "/api/device/code"): ["422", "429", "503"],
    ("post", "/api/device/token"): ["400", "422", "429", "503"],
    ("post", "/api/admin/players/{player_id}/disable"): ["404", "409", "422", "429"],
    ("post", "/api/admin/players/{player_id}/enable"): ["404", "422", "429"],
    ("post", "/api/admin/players/{player_id}/delete"): ["404", "409", "422", "429"],
    ("post", "/api/admin/players/{player_id}/tokens/{token_id}/revoke"): ["404", "422", "429"],
    ("post", "/api/device/lookup"): ["404", "422", "429"],
    ("post", "/api/device/approve"): ["404", "422", "429"],
}

#: Token routes that never answer 403. Reads only : a write authenticated by
#: the session cookie is refused (403) when it does not come from the page (#351).
NO_403 = {
    ("get", "/api/me"),
    ("get", "/api/me/tokens"),
    ("get", "/api/coach/exercises"),
    ("get", "/api/coach/progress"),
}

CONDITIONAL = {("get", "/api/games"), ("get", "/api/positions")}
