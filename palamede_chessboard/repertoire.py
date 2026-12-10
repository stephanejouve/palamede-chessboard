"""Per-player opening repertoire (#373, step 1) : storage and validation.

One PGN per player and colour, with variations, in
``<games_dir>/repertoires/<player_id>/{white,black}.pgn``. Standard PGN, so
a chapter written elsewhere (Lichess study, ChessBase, SCID) imports as is,
and an export opens anywhere.

* The **owner** is always the player of the request's token : the routes
  pass the verified ``player_id``, never a name taken from the body (unlike
  the interim :mod:`palamede_chessboard.player_prefs`).
* **Optimistic concurrency** : every write names the version it replaces
  (``if_match``, the ``ETag`` of the read). Two devices open at once : the
  second write, based on a stale read, is refused instead of silently
  overwriting the first (:class:`StaleVersion`). Creating a colour that
  does not exist yet needs no version ; replacing one does
  (:class:`VersionRequired`).
* Writes are atomic and durable (:mod:`palamede_chessboard._atomic`) under
  an exclusive lock per file. Files are ``0600`` in ``0700`` directories :
  a repertoire is nobody else's business.
* A PGN is accepted only whole : one game, from the standard starting
  position, at least one move, no parse error. Anything else is refused,
  nothing is written.
"""

from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import chess
import chess.pgn

from palamede_chessboard import _atomic
from palamede_chessboard.players import registry

DIRNAME = "repertoires"
COLORS = ("white", "black")
#: A repertoire chapter is text : 256 KiB is thousands of lines.
MAX_BYTES = 256 * 1024
FILE_MODE = 0o600
DIR_MODE = 0o700


class RepertoireError(ValueError):
    """The PGN or the request is refused ; the message is for the player (French)."""


class StaleVersion(RepertoireError):
    """The write is based on a version that is no longer the current one."""


class VersionRequired(RepertoireError):
    """Replacing an existing repertoire without naming the version it replaces."""


class NotFound(RepertoireError):
    """No repertoire for this player and colour."""


@dataclass(frozen=True)
class Summary:
    """What a stored repertoire holds, without its moves."""

    color: str
    lines: int
    positions: int
    version: str
    updated: str

    def to_dict(self) -> dict:
        return {
            "color": self.color,
            "lines": self.lines,
            "positions": self.positions,
            "version": self.version,
            "updated": self.updated,
        }


def _check_color(color: str) -> str:
    if color not in COLORS:
        raise RepertoireError(f"Couleur inconnue « {color} » : white ou black")
    return color


def player_dir(games_dir: Path, player_id: str) -> Path:
    """The player's directory ; the id is re-validated, so no path can escape it."""
    try:
        pid = registry.player_id_of(player_id)
    except registry.RegistryError as exc:
        raise RepertoireError(f"Identifiant de joueur invalide : {player_id!r}") from exc
    return games_dir / DIRNAME / pid


def path_of(games_dir: Path, player_id: str, color: str) -> Path:
    return player_dir(games_dir, player_id) / f"{_check_color(color)}.pgn"


def version_of(text: str) -> str:
    """The version of a stored text : a short digest, sent as the ``ETag``."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def parse(text: str) -> chess.pgn.Game:
    """The single game of ``text`` ; :class:`RepertoireError` for anything else."""
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise RepertoireError(f"PGN trop long (plus de {MAX_BYTES // 1024} Kio)")
    stream = io.StringIO(text)
    game = chess.pgn.read_game(stream)
    if game is None:
        raise RepertoireError("Aucune partie PGN lisible")
    if game.errors:
        raise RepertoireError(f"PGN illisible : {game.errors[0]}")
    if chess.pgn.read_game(stream) is not None:
        raise RepertoireError("Un seul chapitre par couleur : le PGN contient plusieurs parties")
    if game.board().fen() != chess.STARTING_FEN:
        raise RepertoireError("Le répertoire part de la position initiale (pas d'en-tête FEN)")
    if not game.variations:
        raise RepertoireError("Le PGN ne contient aucun coup")
    return game


def _count(game: chess.pgn.Game) -> tuple[int, int]:
    """``(lines, positions)`` : leaves of the tree, and nodes after the start."""
    lines = positions = 0
    stack = list(game.variations)
    while stack:
        node = stack.pop()
        positions += 1
        if node.variations:
            stack.extend(node.variations)
        else:
            lines += 1
    return lines, positions


def _summary(path: Path, color: str, text: str, game: chess.pgn.Game | None = None) -> Summary:
    """The summary of ``text`` stored at ``path`` ; ``game`` spares a second parse."""
    lines, positions = _count(game if game is not None else parse(text))
    updated = datetime.fromtimestamp(path.stat().st_mtime, UTC).isoformat(timespec="seconds")
    return Summary(color, lines, positions, version_of(text), updated)


def read(games_dir: Path, player_id: str, color: str) -> str:
    """The stored PGN ; :class:`NotFound` if there is none."""
    path = path_of(games_dir, player_id, color)
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise NotFound(f"Pas de répertoire {color} pour ce joueur") from exc


def overview(games_dir: Path, player_id: str) -> dict[str, dict | None]:
    """Per colour, the :class:`Summary` as a dict, or ``None`` when absent."""
    result: dict[str, dict | None] = {}
    for color in COLORS:
        path = path_of(games_dir, player_id, color)
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            result[color] = None
            continue
        result[color] = _summary(path, color, text).to_dict()
    return result


def _check_version(path: Path, if_match: str | None) -> None:
    """Refuse a write that does not name the current version (none when absent)."""
    try:
        current: str | None = version_of(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        current = None
    if current is None:
        if if_match is not None:
            raise StaleVersion("Ce répertoire a été supprimé depuis votre lecture")
        return
    if if_match is None:
        raise VersionRequired("Indiquez la version remplacée (If-Match) : relisez le répertoire")
    if if_match != current:
        raise StaleVersion("Le répertoire a changé depuis votre lecture : relisez-le")


def write(
    games_dir: Path, player_id: str, color: str, text: str, *, if_match: str | None
) -> Summary:
    """Replace (or create) the player's repertoire for ``color`` ; the new summary."""
    game = parse(text)
    path = path_of(games_dir, player_id, color)
    path.parent.mkdir(mode=DIR_MODE, parents=True, exist_ok=True)
    with _atomic.locked(path):
        _check_version(path, if_match)
        _atomic.write_text(path, text, mode=FILE_MODE)
        # Under the lock : the date is the one of this write, not of a later one.
        return _summary(path, color, text, game)


def delete(games_dir: Path, player_id: str, color: str, *, if_match: str | None) -> None:
    """Remove the player's repertoire for ``color`` ; it must exist and be the one read."""
    path = path_of(games_dir, player_id, color)
    if not path.parent.is_dir():
        raise NotFound(f"Pas de répertoire {color} pour ce joueur")
    with _atomic.locked(path):
        if not path.exists():
            raise NotFound(f"Pas de répertoire {color} pour ce joueur")
        _check_version(path, if_match)
        path.unlink()
        _atomic.fsync_dir(path.parent)
