"""Per-route annotations of the viewer's API (#264) : token, summaries,
success schemas, media types and error codes read in the handlers.

Assembled by :mod:`palamede_chessboard.viewer.openapi_doc`.
"""

from __future__ import annotations

from palamede_chessboard.viewer import openapi_accounts as accounts
from palamede_chessboard.viewer import openapi_admin as admin
from palamede_chessboard.viewer import openapi_annotations as coach_shapes
from palamede_chessboard.viewer import openapi_hardware as hardware
from palamede_chessboard.viewer import openapi_imports as imports
from palamede_chessboard.viewer import openapi_openings as opening_trail
from palamede_chessboard.viewer import openapi_repertoire as repertoire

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
    ("get", "/api/bots"),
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
    ("get", "/api/coach/exercises"),
    ("post", "/api/coach/exercises/{exercise_id}/start"),
    ("post", "/api/coach/exercises/{exercise_id}/answer"),
    ("get", "/api/coach/progress"),
    ("get", "/api/coach/reports/{game_id}"),
} | admin.TOKEN_ROUTES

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
    ("get", "/api/bots"): (
        "Bots Maia disponibles",
        "Liste des comptes `bot-maia-<elo>` actifs (type `agent`, non désactivés) pour les "
        "parties d'entraînement non classées (#320). Aucun compte humain ni autre agent.",
        "parties",
    ),
    ("post", "/api/games"): (
        "Ouvrir une partie",
        "Partie non classée ouverte par le joueur du jeton, contre un agent ou un bot (`bot-*`, "
        "pour un créateur humain seulement), optionnellement depuis une position `starting_fen` "
        "(#320, #407). 5 parties en cours au plus par créateur (429 au-delà).",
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
} | admin.DOCS

#: Success response schema of the JSON routes.
OK_SCHEMAS = {
    ("get", "/api/games"): "GamesList",
    ("get", "/api/bots"): "MaiaBots",
    ("post", "/api/games"): "CreatedGame",
    ("post", "/api/lessons"): "CreatedLesson",
    ("get", "/api/clock"): "ClockResponse",
    ("get", "/api/positions"): "PositionsResponse",
    ("get", "/api/coach/exercises"): "ExercisesResponse",
    ("post", "/api/coach/exercises/{exercise_id}/start"): "ExerciseStartResponse",
    ("post", "/api/coach/exercises/{exercise_id}/answer"): "ExerciseAnswerResponse",
    ("get", "/api/coach/progress"): "Progress",
    ("get", "/api/games/{game_id}/seat"): "Seat",
} | admin.OK_SCHEMAS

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
    "412": "Version périmée : la ressource a changé depuis la lecture (If-Match)",
    "413": "Corps trop volumineux",
    "422": "Corps ou paramètre refusé",
    "428": "Version requise : renvoyer l'ETag de la lecture en If-Match",
    "429": "Trop de parties en cours pour ce créateur",
    "502": "Service externe (Lichess) indisponible",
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
} | admin.EXTRA_ERRORS

#: Token routes that never answer 403. Reads only : a write authenticated by
#: the session cookie is refused (403) when it does not come from the page (#351).
NO_403 = {
    ("get", "/api/bots"),
    ("get", "/api/coach/exercises"),
    ("get", "/api/coach/progress"),
}

CONDITIONAL = {("get", "/api/games"), ("get", "/api/positions")}

# The repertoire routes (#373), annotated apart like the admin ones.
TOKEN_ROUTES |= repertoire.TOKEN_ROUTES
DOCS |= repertoire.DOCS
OK_SCHEMAS |= repertoire.OK_SCHEMAS
MEDIA_TYPES |= repertoire.MEDIA_TYPES
EXTRA_ERRORS |= repertoire.EXTRA_ERRORS
NO_403 |= repertoire.NO_403
# The coach's board shapes (#395), annotated apart.
TOKEN_ROUTES |= coach_shapes.TOKEN_ROUTES
DOCS |= coach_shapes.DOCS
OK_SCHEMAS |= coach_shapes.OK_SCHEMAS
EXTRA_ERRORS |= coach_shapes.EXTRA_ERRORS
NO_403 |= coach_shapes.NO_403
# The opening's trail along a line (#147), public.
TOKEN_ROUTES |= opening_trail.TOKEN_ROUTES
DOCS |= opening_trail.DOCS
OK_SCHEMAS |= opening_trail.OK_SCHEMAS
EXTRA_ERRORS |= opening_trail.EXTRA_ERRORS
NO_403 |= opening_trail.NO_403

# The import routes (#376), annotated apart too.
TOKEN_ROUTES |= imports.TOKEN_ROUTES
DOCS |= imports.DOCS
OK_SCHEMAS |= imports.OK_SCHEMAS
MEDIA_TYPES |= imports.MEDIA_TYPES
EXTRA_ERRORS |= imports.EXTRA_ERRORS
NO_403 |= imports.NO_403

# The account routes (#351) : session, sign-up, tokens, recovery, pairing.
TOKEN_ROUTES |= accounts.TOKEN_ROUTES
DOCS |= accounts.DOCS
OK_SCHEMAS |= accounts.OK_SCHEMAS
EXTRA_ERRORS |= accounts.EXTRA_ERRORS
NO_403 |= accounts.NO_403

# The unified hardware status routes (#147 step 5, #298, #396).
TOKEN_ROUTES |= hardware.TOKEN_ROUTES
DOCS |= hardware.DOCS
OK_SCHEMAS |= hardware.OK_SCHEMAS
EXTRA_ERRORS |= hardware.EXTRA_ERRORS
NO_403 |= hardware.NO_403
