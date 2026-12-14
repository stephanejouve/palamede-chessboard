"""Games played elsewhere, imported to be analysed (#376) : validation and storage.

A finished game, from a pasted PGN or a Lichess link, is stored for the
player who imports it, in ``<games_dir>/imports/<player_id>/<game_id>.pgn``.

* **Private by construction.** Nothing that reads the games directory
  (listing, Elo, coach, matchmaking, ``GameState.load`` of a route) looks
  into that sub-directory : for anyone but its owner, the game does not
  exist. Files are ``0600`` in ``0700`` directories, as the repertoire.
* **Sensitive headers removed first.** A PGN exported by the Chessnut app
  carries a ``LichessToken``. Every header whose name holds ``token``,
  ``secret``, ``password`` or ``auth`` is dropped before anything is written,
  logged or echoed ; only its *name* is returned (``stripped_headers``).
* **Out of the Elo.** Any ``Rated`` header is dropped (``rated=False``), and
  ``Mode`` says ``import``.
* **One id per game.** ``import.lichess.<id>`` for a Lichess game, by its
  link or by the ``Site`` of its PGN ; ``import.<digest>`` of the moves
  otherwise. Importing it again is refused (:class:`AlreadyImported`).
* **Lichess, and nothing else.** The server never fetches a URL it is
  given : it takes the game id out of a ``lichess.org`` link and builds the
  export URL itself, without following redirects, with a short timeout and
  the size cap.
"""

from __future__ import annotations

import hashlib
import io
import logging
import re
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import chess
import chess.pgn

from palamede_chessboard import _atomic, repertoire
from palamede_chessboard.chessboard_state import GameState
from palamede_chessboard.errors import ChessboardError
from palamede_chessboard.metadata import FORBIDDEN_IN_HEADER
from palamede_chessboard.paths import GAME_ID_PATTERN
from palamede_chessboard.pgn_io import metadata_from_headers
from palamede_chessboard.players import registry
from palamede_chessboard.repertoire import DIR_MODE, FILE_MODE

log = logging.getLogger(__name__)

DIRNAME = "imports"
#: Same cap as a repertoire chapter : a long game with clocks is a few KiB.
MAX_BYTES = repertoire.MAX_BYTES
PREFIX = "import."
LICHESS_PREFIX = "import.lichess."
MODE = "import"
SENSITIVE_HEADER = re.compile(r"token|secret|password|auth", re.IGNORECASE)
#: A Lichess game id : 8 characters ; a player's link adds 4 more.
LICHESS_ID = re.compile(r"^([A-Za-z0-9]{8})(?:[A-Za-z0-9]{4})?$")
LICHESS_HOSTS = frozenset({"lichess.org", "www.lichess.org"})
LICHESS_EXPORT = "https://lichess.org/game/export/{id}?clocks=true&evals=false&opening=true"
FETCH_TIMEOUT = 5.0


class ImportRefused(ValueError):
    """The game or the request is refused ; the message is for the player (French)."""


class TooLarge(ImportRefused):
    """The PGN is over :data:`MAX_BYTES`."""


class AlreadyImported(ImportRefused):
    """The player has already imported this game."""


class NotFound(ImportRefused):
    """No such imported game for this player."""


class LichessUnavailable(ImportRefused):
    """Lichess did not answer, or answered an error that is not the player's."""


@dataclass(frozen=True)
class Imported:
    """What an imported game is, without its moves."""

    game_id: str
    white: str
    black: str
    result: str
    date: str
    site: str
    plies: int
    imported: str

    def to_dict(self) -> dict:
        return {
            "game_id": self.game_id,
            "white": self.white,
            "black": self.black,
            "result": self.result,
            "date": self.date,
            "site": self.site,
            "plies": self.plies,
            "imported": self.imported,
        }


# ---- where ------------------------------------------------------------------


def player_dir(games_dir: Path, player_id: str) -> Path:
    """The player's directory ; the id is re-validated, so no path can escape it.

    Also the ``games_dir`` to give ``GameState.load`` for an imported game.
    """
    try:
        pid = registry.player_id_of(player_id)
    except registry.RegistryError as exc:
        raise ImportRefused(f"Identifiant de joueur invalide : {player_id!r}") from exc
    return games_dir / DIRNAME / pid


def path_of(games_dir: Path, player_id: str, game_id: str) -> Path:
    """The file of an imported game ; :class:`NotFound` for an id that is no file name."""
    if not GAME_ID_PATTERN.match(game_id):  # no "/", no leading "." : stays in the dir
        raise NotFound("Partie importée introuvable")
    return player_dir(games_dir, player_id) / f"{game_id}.pgn"


# ---- what -------------------------------------------------------------------


def lichess_id_of(link: str) -> str:
    """The 8-character game id of a Lichess link (or of a bare id) ; refused otherwise."""
    text = link.strip()
    if LICHESS_ID.match(text):
        return text[:8]
    parsed = urllib.parse.urlsplit(text)
    segments = [s for s in parsed.path.split("/") if s]
    if segments[:1] == ["game"]:  # the Site of a Lichess export : lichess.org/game/<id>
        segments = segments[1:]
    if parsed.scheme in ("http", "https") and parsed.hostname in LICHESS_HOSTS and segments:
        found = LICHESS_ID.match(segments[0])
        if found:
            return found.group(1)
    raise ImportRefused("Lien non reconnu : seule une partie lichess.org peut être importée")


def _lichess_id_in(headers: chess.pgn.Headers) -> str | None:
    """The Lichess id a PGN names : ``Site`` if on lichess.org, else ``GameId`` (Lichess)
    or ``LichessGameId`` (Chessnut). A bare ``GameId`` elsewhere would be another site's."""
    site = headers.get("Site", "")
    candidates = [site, headers.get("LichessGameId", "")]
    if "lichess.org" in site:
        candidates.append(headers.get("GameId", ""))
    for value in candidates:
        try:
            return lichess_id_of(value)
        except ImportRefused:
            continue
    return None


def _game_id(game: chess.pgn.Game, lichess_id: str | None) -> str:
    lichess = lichess_id or _lichess_id_in(game.headers)
    if lichess:
        return LICHESS_PREFIX + lichess
    moves = " ".join(move.uci() for move in game.mainline_moves())
    digest = hashlib.sha256(f"{game.board().fen()}|{moves}".encode()).hexdigest()
    return PREFIX + digest[:16]


def _strip_sensitive(game: chess.pgn.Game) -> list[str]:
    """Drop the headers that may hold a credential ; their names, sorted."""
    stripped = sorted(name for name in game.headers if SENSITIVE_HEADER.search(name))
    for name in stripped:
        del game.headers[name]
    return stripped


def _check_headers(game: chess.pgn.Game) -> None:
    """Refuse a header value the PGN writer cannot write back (#128) ; never echo it."""
    for name, value in game.headers.items():
        if any(c in FORBIDDEN_IN_HEADER or unicodedata.category(c) == "Cc" for c in value):
            raise ImportRefused(f"En-tête {name} : caractère interdit (guillemet, accolade, \\)")


def parse(text: str) -> tuple[chess.pgn.Game, list[str]]:
    """The single finished game of ``text``, cleaned ; and the headers stripped.

    The sensitive headers go first, before any check that could quote the PGN.
    """
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise TooLarge(f"PGN trop long (plus de {MAX_BYTES // 1024} Kio)")
    stream = io.StringIO(text)
    game = chess.pgn.read_game(stream)
    if game is None:
        raise ImportRefused("Aucune partie PGN lisible")
    stripped = _strip_sensitive(game)
    if game.errors:
        raise ImportRefused("PGN illisible : un coup est illégal ou mal écrit")
    if chess.pgn.read_game(stream) is not None:
        raise ImportRefused("Une seule partie à la fois : le PGN en contient plusieurs")
    if not game.variations:
        raise ImportRefused("Le PGN ne contient aucun coup")
    if game.headers.get("Result", "*") not in ("1-0", "0-1", "1/2-1/2"):
        raise ImportRefused("La partie n'est pas terminée : seule une partie finie s'importe")
    game.headers.pop("Rated", None)
    game.headers["Mode"] = MODE
    _check_headers(game)
    return game, stripped


# ---- Lichess ----------------------------------------------------------------


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect is an error : the server goes to the export URL it built, nowhere else."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def fetch_lichess(lichess_id: str) -> str:
    """The PGN Lichess exports for ``lichess_id`` (public, no account)."""
    if not LICHESS_ID.match(lichess_id):
        raise ImportRefused("Identifiant de partie Lichess invalide")
    request = urllib.request.Request(
        LICHESS_EXPORT.format(id=lichess_id[:8]),
        headers={"Accept": "application/x-chess-pgn", "User-Agent": "palamede-chessboard"},
    )
    try:
        with _OPENER.open(request, timeout=FETCH_TIMEOUT) as response:
            data = response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise ImportRefused("Partie Lichess introuvable : vérifiez le lien") from exc
        log.warning("imports : Lichess answered %s for %s", exc.code, lichess_id)
        raise LichessUnavailable("Lichess refuse la demande : réessayez plus tard") from exc
    except (urllib.error.URLError, OSError) as exc:
        log.warning("imports : Lichess unreachable for %s (%s)", lichess_id, type(exc).__name__)
        raise LichessUnavailable("Lichess ne répond pas : réessayez plus tard") from exc
    # One byte over the cap is enough for parse() to refuse it ; no more is read.
    return data.decode("utf-8", errors="replace")


# ---- store ------------------------------------------------------------------


def _summary(game_id: str, headers: chess.pgn.Headers, plies: int, path: Path) -> Imported:
    imported = datetime.fromtimestamp(path.stat().st_mtime, UTC).isoformat(timespec="seconds")
    return Imported(
        game_id=game_id,
        white=headers.get("White", "?"),
        black=headers.get("Black", "?"),
        result=headers.get("Result", "*"),
        date=headers.get("Date", "????.??.??"),
        site=headers.get("Site", "?"),
        plies=plies,
        imported=imported,
    )


def store(
    games_dir: Path, player_id: str, text: str, *, lichess_id: str | None = None
) -> tuple[Imported, list[str]]:
    """Import the finished game of ``text`` for ``player_id`` ; its summary, headers stripped.

    ``lichess_id`` : the game fetched by its link has its id from the link, whatever its headers.
    """
    game, stripped = parse(text)
    game_id = _game_id(game, lichess_id)
    try:
        metadata_from_headers(game_id, dict(game.headers), game.end().comment)
    except ChessboardError as exc:
        raise ImportRefused("En-têtes PGN illisibles par palamède") from exc
    path = path_of(games_dir, player_id, game_id)
    path.parent.mkdir(mode=DIR_MODE, parents=True, exist_ok=True)
    with _atomic.locked(path):
        if path.exists():
            raise AlreadyImported(f"Partie déjà importée : {game_id}")
        _atomic.write_text(path, str(game) + "\n", mode=FILE_MODE)
        summary = _summary(game_id, game.headers, game.end().ply(), path)
    log.info("imports : %s imported %s (stripped %s)", player_id, game_id, stripped or "none")
    return summary, stripped


def store_lichess(games_dir: Path, player_id: str, link: str) -> tuple[Imported, list[str]]:
    """Import the Lichess game of ``link`` ; the id is checked before any request."""
    lichess_id = lichess_id_of(link)
    path = path_of(games_dir, player_id, LICHESS_PREFIX + lichess_id)
    if path.exists():  # spares Lichess a request ; store() checks again under the lock
        raise AlreadyImported(f"Partie déjà importée : {LICHESS_PREFIX + lichess_id}")
    return store(games_dir, player_id, fetch_lichess(lichess_id), lichess_id=lichess_id)


def read(games_dir: Path, player_id: str, game_id: str) -> str:
    """The stored PGN ; :class:`NotFound` if this player has no such import."""
    try:
        return path_of(games_dir, player_id, game_id).read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise NotFound("Partie importée introuvable") from exc


def load(games_dir: Path, player_id: str, game_id: str) -> GameState:
    """The import as a game, to replay it ; :class:`NotFound` if this player has none."""
    path = path_of(games_dir, player_id, game_id)
    try:
        return GameState.load(game_id, games_dir=path.parent)
    except ChessboardError as exc:  # absent or unreadable : the same answer
        raise NotFound("Partie importée introuvable") from exc


def listing(games_dir: Path, player_id: str) -> list[dict]:
    """The player's imports, the most recent first."""
    directory = player_dir(games_dir, player_id)
    if not directory.is_dir():
        return []
    found = []
    for path in directory.glob(f"{PREFIX}*.pgn"):
        with path.open(encoding="utf-8") as f:
            game = chess.pgn.read_game(f)
        if game is None:
            log.warning("imports : unreadable %s", path)
            continue
        found.append(_summary(path.stem, game.headers, game.end().ply(), path))
    found.sort(key=lambda s: (s.imported, s.game_id), reverse=True)
    return [s.to_dict() for s in found]


def delete(games_dir: Path, player_id: str, game_id: str) -> None:
    """Remove one of the player's imports ; :class:`NotFound` if there is none."""
    path = path_of(games_dir, player_id, game_id)
    if not path.parent.is_dir():
        raise NotFound("Partie importée introuvable")
    with _atomic.locked(path):
        if not path.exists():
            raise NotFound("Partie importée introuvable")
        path.unlink()
        _atomic.fsync_dir(path.parent)
