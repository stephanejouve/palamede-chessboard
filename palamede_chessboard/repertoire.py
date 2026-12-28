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
* A PGN is accepted only whole : from the standard starting position, at
  least one move, no parse error. Anything else is refused, nothing is
  written.
* **Several chapters** (a Lichess study export, step 3a) are merged into one
  tree with variations : a move already in the tree is not repeated, its
  comments and NAGs are kept. The merged tree is stored as one standard PGN
  game, so the export still opens anywhere. A chapter without moves (the
  introduction of a study) is skipped ; one chapter refused refuses all.
  A single game is stored as sent.
* **Built piece by piece** (step 3d) : :func:`merge` adds a PGN to the tree
  already stored instead of replacing it.
"""

from __future__ import annotations

import hashlib
import io
import re
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path

import chess
import chess.pgn

from palamede_chessboard import _atomic, study_tree
from palamede_chessboard.players import registry

DIRNAME = "repertoires"
COLORS = ("white", "black")
#: A repertoire chapter is text : 256 KiB is thousands of lines.
MAX_BYTES = 256 * 1024
#: Plies kept at an import (step 3e) : an opening, not the endgame of a model game.
MAX_PLY = 30
#: The most a caller may ask for (``max_ply``).
MAX_PLY_LIMIT = 200
#: Variants a study chapter may carry : Lichess says « From Position » for a FEN start.
STANDARD_VARIANTS = ("", "standard", "from position")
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
    #: Only on a write : what the import did with the chapters sent.
    imported: dict | None = None

    def to_dict(self) -> dict:
        shown = {
            "color": self.color,
            "lines": self.lines,
            "positions": self.positions,
            "version": self.version,
            "updated": self.updated,
        }
        if self.imported is not None:
            shown["imported"] = self.imported
        return shown


@dataclass(frozen=True)
class Prepared:
    """A PGN ready to store : the tree, the text written, what became of each chapter."""

    game: chess.pgn.Game
    text: str
    imported: dict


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


def review_path(games_dir: Path, player_id: str, color: str) -> Path:
    """Where the review of ``color`` is kept (:mod:`.repertoire_review`), next to its PGN."""
    return player_dir(games_dir, player_id) / f"review_{_check_color(color)}.json"


def version_of(text: str) -> str:
    """The version of a stored text : a short digest, sent as the ``ETag``."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _name(game: chess.pgn.Game, number: int) -> str:
    """How a chapter is named in a refusal : its number, and its ``Event`` if any."""
    event = game.headers.get("Event", "?")
    return f"chapitre {number}" + (f" « {event} »" if event not in ("", "?") else "")


def _chapters(text: str) -> tuple[list[tuple[int, chess.pgn.Game]], int]:
    """The chapters of ``text`` with moves, numbered, and how many had none.

    A chapter without moves (a study's introduction or summary, even with a
    FEN) is skipped before anything else is checked (step 3e). One chapter
    refused (unreadable, a variant other than standard) refuses all.
    """
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise RepertoireError(f"PGN trop long (plus de {MAX_BYTES // 1024} Kio)")
    stream = io.StringIO(text)
    games: list[chess.pgn.Game] = []
    while (game := chess.pgn.read_game(stream)) is not None:
        games.append(game)
    if not games:
        raise RepertoireError("Aucune partie PGN lisible")
    several = len(games) > 1
    kept: list[tuple[int, chess.pgn.Game]] = []
    for number, game in enumerate(games, start=1):
        where = f" ({_name(game, number)})" if several else ""
        if game.errors:
            raise RepertoireError(f"PGN illisible{where} : {game.errors[0]}")
        if not game.variations:
            continue
        if game.headers.get("Variant", "").strip().lower() not in STANDARD_VARIANTS:
            raise RepertoireError(
                f"Variante non prise en charge{where} : échecs classiques seulement"
            )
        kept.append((number, game))
    return kept, len(games) - len(kept)


def label(game: chess.pgn.Game) -> str:
    """What names a chapter : its ``Event`` (a study's « Étude: Chapitre »), else ECO and opening.

    The opening itself is named by position (:mod:`.openings`) : the chapter's
    own title comes first.
    """
    event = game.headers.get("Event", "").strip(" ?")
    if event:
        return event
    eco, opening = game.headers.get("ECO", ""), game.headers.get("Opening", "")
    return " ".join(part for part in (eco, opening) if part not in ("", "?"))


def chapter_mark(name: str) -> str:
    """The command keeping a chapter's ``name`` where its line ends ; ``""`` without a name.

    Apart from the comment's text, it is read back by :mod:`.repertoire_chapters`
    and left out of the comment shown, like any ``[%…]``.
    """
    cleaned = " ".join(re.sub(r"[\[\]{}]", " ", name).split())
    return f"[%chapter {cleaned}]" if cleaned else ""


def _merge_comment(node: chess.pgn.GameNode, comment: str) -> None:
    if comment and comment not in node.comment:
        node.comment = f"{node.comment} {comment}".strip()


def _graft(target: chess.pgn.GameNode, source: chess.pgn.GameNode) -> None:
    """Add ``source``'s variations under ``target``, reusing the moves already there."""
    for variation in source.variations:
        child = next((v for v in target.variations if v.move == variation.move), None)
        if child is None:
            child = target.add_variation(
                variation.move,
                comment=variation.comment,
                starting_comment=variation.starting_comment,
                nags=variation.nags,
            )
        else:
            _merge_comment(child, variation.comment)
            if (
                variation.starting_comment
                and variation.starting_comment not in child.starting_comment
            ):
                child.starting_comment = (
                    f"{child.starting_comment} {variation.starting_comment}".strip()
                )
            child.nags |= variation.nags
        _graft(child, variation)


def _end_of(target: chess.pgn.GameNode, chapter: chess.pgn.Game) -> chess.pgn.GameNode:
    """The node under ``target`` where ``chapter``'s main line ends (grafted before)."""
    node = target
    for move in chapter.mainline_moves():
        node = next(v for v in node.variations if v.move == move)
    return node


def _with_moves(text: str) -> tuple[list[tuple[int, chess.pgn.Game]], dict]:
    """The numbered chapters of ``text`` that have moves, and the start of the ``imported`` report."""
    chapters, empty = _chapters(text)
    if not chapters:
        raise RepertoireError("Le PGN ne contient aucun coup")
    return chapters, {
        "chapters": len(chapters) + empty,
        "empty": empty,
        "duplicates": 0,
        "truncated": 0,
        "unattached": [],
    }


def _graft_chapters(
    tree: chess.pgn.Game, chapters: list[tuple[int, chess.pgn.Game]], imported: dict
) -> None:
    """Graft each chapter on ``tree`` ; a chapter adding nothing is a duplicate.

    A chapter starting from a FEN grafts on the position it names, met in the
    tree or in a chapter grafted before ; passes go on while one more grafts.
    The ones left (no such position) are named in ``imported["unattached"]``.
    """
    pending = list(chapters)
    grafted = True
    while pending and grafted:
        grafted = False
        for number, chapter in list(pending):
            target = study_tree.target(tree, chapter)
            if target is None:
                continue
            pending.remove((number, chapter))
            grafted = True
            before = str(tree)
            held = study_tree.held(target, chapter)
            _graft(target, chapter)
            study_tree.keep_intro(target, chapter, held)
            if str(tree) == before:  # nothing new : no move, comment or NAG
                imported["duplicates"] += 1
            elif named := chapter_mark(label(chapter)):  # the line is named where it ends
                _merge_comment(_end_of(target, chapter), named)
    imported["unattached"] = [_name(chapter, number) for number, chapter in pending]


def _stored(tree: chess.pgn.Game) -> str:
    """The text of a merged tree ; refused past :data:`MAX_BYTES`."""
    stored = str(tree) + "\n"
    if len(stored.encode("utf-8")) > MAX_BYTES:
        raise RepertoireError(f"Répertoire fusionné trop long (plus de {MAX_BYTES // 1024} Kio)")
    return stored


#: Headers python-chess adds to every game it reads, empty : not written back.
_ROSTER_DEFAULTS = {"Site": "?", "Date": "????.??.??", "Round": "?", "White": "?", "Black": "?"}


def _tidy(tree: chess.pgn.Game) -> chess.pgn.Game:
    """``tree`` without the empty roster headers the reading added (step 3d)."""
    for name, empty in _ROSTER_DEFAULTS.items():
        if tree.headers.get(name) == empty:
            del tree.headers[name]
    return tree


def _new_tree(chapters: int) -> chess.pgn.Game:
    tree = chess.pgn.Game.without_tag_roster()
    tree.headers["Event"] = f"Répertoire ({chapters} chapitres)"
    tree.headers["Result"] = "*"
    return tree


def prepare(text: str, *, max_ply: int | None = None) -> Prepared:
    """The tree of ``text`` and the text to store ; :class:`RepertoireError` if refused.

    ``max_ply`` set : an import (step 3e), the chapters are cleaned and cut
    (:func:`.study_tree.trim`). Unset : the repertoire as stored, read again as it is.
    A single chapter from the start, left unchanged, is stored as sent.
    """
    chapters, imported = _with_moves(text)
    if max_ply is not None:
        imported["truncated"] = sum(study_tree.trim(chapter, max_ply) for _, chapter in chapters)
    single = imported["chapters"] == 1 and chapters[0][1].board().fen() == chess.STARTING_FEN
    if single and (max_ply is None or str(chapters[0][1]) == str(_reread(text))):
        return Prepared(chapters[0][1], text, imported)
    merged = _new_tree(len(chapters))
    _graft_chapters(merged, chapters, imported)
    if not merged.variations:
        raise RepertoireError(
            "Aucun chapitre ne part de la position initiale ni ne rejoint une position du répertoire"
        )
    return Prepared(merged, _stored(merged), imported)


def _reread(text: str) -> chess.pgn.Game:
    """``text``'s first game as read, untouched : to know if cleaning changed a chapter."""
    game = chess.pgn.read_game(io.StringIO(text))
    assert game is not None  # _chapters has read it already
    return game


def parse(text: str) -> chess.pgn.Game:
    """The tree of ``text``, its chapters merged ; :class:`RepertoireError` if refused."""
    return prepare(text).game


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
    games_dir: Path,
    player_id: str,
    color: str,
    text: str,
    *,
    if_match: str | None,
    max_ply: int = MAX_PLY,
) -> Summary:
    """Replace (or create) the player's repertoire for ``color`` ; the new summary.

    Several chapters are merged first (:func:`prepare`) : what is stored, and
    versioned, is the merged tree, and ``imported`` says what became of them.
    """
    prepared = prepare(text, max_ply=max_ply)
    path = path_of(games_dir, player_id, color)
    path.parent.mkdir(mode=DIR_MODE, parents=True, exist_ok=True)
    with _atomic.locked(path):
        _check_version(path, if_match)
        _atomic.write_text(path, prepared.text, mode=FILE_MODE)
        # Under the lock : the date is the one of this write, not of a later one.
        summary = _summary(path, color, prepared.text, prepared.game)
    return replace(summary, imported=prepared.imported)


def merge(
    games_dir: Path,
    player_id: str,
    color: str,
    text: str,
    *,
    if_match: str | None,
    max_ply: int = MAX_PLY,
) -> Summary:
    """Add the chapters of ``text`` to the player's repertoire for ``color`` (step 3d).

    The repertoire is built piece by piece : each PGN is grafted on the tree
    already stored, a move already there is not repeated. Creating the colour
    needs no version ; adding to it names the version read, like a
    replacement. ``imported`` says what became of the chapters, and ``added``
    how many positions are new. The review keeps its progress : it is kept
    by position (:mod:`.repertoire_review`).
    """
    chapters, imported = _with_moves(text)
    imported["truncated"] = sum(study_tree.trim(chapter, max_ply) for _, chapter in chapters)
    path = path_of(games_dir, player_id, color)
    path.parent.mkdir(mode=DIR_MODE, parents=True, exist_ok=True)
    with _atomic.locked(path):
        _check_version(path, if_match)
        try:
            current: str | None = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            current = None
        tree = _tidy(parse(current)) if current is not None else _new_tree(len(chapters))
        before, unchanged = _count(tree)[1], str(tree)
        _graft_chapters(tree, chapters, imported)
        if current is not None and str(tree) == unchanged:
            # Nothing new : the file and its version stay as they were.
            summary = _summary(path, color, current, tree)
        else:
            stored = _stored(tree)
            _atomic.write_text(path, stored, mode=FILE_MODE)
            summary = _summary(path, color, stored, tree)
    return replace(summary, imported={**imported, "added": summary.positions - before})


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
        # The review goes with the repertoire it was kept on.
        review_path(games_dir, player_id, color).unlink(missing_ok=True)
        _atomic.fsync_dir(path.parent)
