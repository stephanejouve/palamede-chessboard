"""Spaced review of the player's opening repertoire (#373, step 3b).

The repertoire (:mod:`palamede_chessboard.repertoire`) is a tree of moves ;
the review works on **positions** :

* **Compiled by position.** Every position of the tree is keyed by
  ``board.epd()`` : placement, side to move, castling rights and an en
  passant square only when the capture is legal. Two move orders reaching
  the same position are the same position (a transposition), and the moves
  the repertoire plans there are the **union** of every line's : the result
  does not depend on the order the tree is read in.
* **A question** is a position where the player is to move and the
  repertoire plans at least one move ; any planned move is right.
* **Stateless steps.** The client sends the moves played since the start
  and, when it is the player's turn, the move tried. The server replays
  them (each must be in the repertoire), judges the move, records the
  verdict and plays the opponent's reply. A move that cannot be read or is
  illegal is refused (:class:`ReviewRefused`) and counts for nothing ; a
  legal move the repertoire does not plan is a miss.
* **The schedule.** A miss comes back the next day ; successes push the next
  review :data:`INTERVALS` days away ; :data:`MASTERY` successes on
  different days master the position, which leaves the queue until it is
  missed again. A success the day of a miss, or a second one the same day,
  does not count. Days are the players' (:func:`drill_progress.today`).
* **The reply** the server plays leads, among the repertoire's replies, to
  the nearest position due, else never seen, else the first one (search by
  position, each visited once : transpositions are not explored twice).
* **One chapter** (#147, step 2b) : a review may keep to one study chapter
  (:mod:`.repertoire_chapters`). The verdict is the whole repertoire's (the
  schedule stays true) ; the replies, the way and the end keep to the
  chapter, and a right move leaving it is shown, then taken back like a
  miss (``off_chapter``) : the player plays the chapter's.
* **Stored** in ``review_{color}.json`` next to the repertoire, ``0600``,
  written atomically under a lock, with the version of the repertoire it was
  computed on. After a new import the state is **reconciled** : positions
  gone are dropped, new ones are never seen, the others keep their progress.
"""

from __future__ import annotations

import json
from collections import deque
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

import chess
import chess.pgn

from palamede_chessboard import _atomic, openings, repertoire, repertoire_chapters, repertoire_notes
from palamede_chessboard.drill_progress import today

MASTERY = 3
#: The start of every repertoire : the position where all its chapters pass.
START = chess.Board().epd()
#: Days to the next review after the 1st and the 2nd success ; the 3rd masters.
INTERVALS = (1, 3)
#: Moves a client may send : far beyond any opening line.
MAX_PLIES = 400
FILE_MODE = 0o600


class ReviewRefused(repertoire.RepertoireError):
    """A step that cannot be judged ; nothing is recorded. The message is for the player."""


@dataclass(frozen=True)
class Tree:
    """A repertoire compiled by position : ``edges[epd][uci]`` is the position reached."""

    color: str
    version: str
    edges: dict[str, dict[str, str]]
    #: EPD → the study chapters of the lines through it (:mod:`.repertoire_chapters`).
    chapters: dict[str, tuple[str, ...]] = field(default_factory=dict)
    #: (EPD, UCI) → the study's comment and shapes of the move (:mod:`.repertoire_notes`).
    notes: dict[tuple[str, str], dict] = field(default_factory=dict)

    @property
    def side(self) -> chess.Color:
        return chess.WHITE if self.color == "white" else chess.BLACK

    def is_mine(self, epd: str) -> bool:
        return (epd.split(" ")[1] == "w") == (self.side == chess.WHITE)

    @property
    def questions(self) -> set[str]:
        return {epd for epd in self.edges if self.is_mine(epd)}

    def within(self, chapter: str | None, epd: str) -> bool:
        """``epd`` is on a line of ``chapter`` ; always, without a chapter."""
        return chapter is None or chapter in self.chapters.get(epd, ())

    def onward(self, chapter: str | None, epd: str) -> dict[str, str]:
        """The planned moves from ``epd`` that stay in ``chapter`` : ``{uci: epd}``."""
        moves = self.edges.get(epd, {})
        return {uci: after for uci, after in moves.items() if self.within(chapter, after)}


#: NAGs of a move to avoid : « ? », « ?? », « ?! ». « !? » stays a move to play.
BAD_NAGS = frozenset({chess.pgn.NAG_MISTAKE, chess.pgn.NAG_BLUNDER, chess.pgn.NAG_DUBIOUS_MOVE})


def _compile(game: chess.pgn.Game, side: chess.Color) -> dict[str, dict[str, str]]:
    """``epd → {uci: epd}`` over the whole tree, iteratively (a line may be long).

    A move of ``side`` marked as a mistake (:data:`BAD_NAGS`) is never a move
    to play, and its sequel is not reviewed (step 3e) : a study often shows
    the trap in its main line and the right answer in a variation.
    """
    edges: dict[str, dict[str, str]] = {}
    stack: list[tuple[chess.pgn.GameNode, chess.Board]] = [(game, game.board())]
    while stack:
        node, board = stack.pop()
        here = board.epd()
        for child in node.variations:
            if board.turn == side and child.nags & BAD_NAGS:
                continue
            after = board.copy(stack=False)
            after.push(child.move)
            edges.setdefault(here, {})[child.move.uci()] = after.epd()
            stack.append((child, after))
    return edges


@lru_cache(maxsize=16)
def _compiled(text: str, color: str) -> dict[str, dict[str, str]]:
    return _compile(repertoire.parse(text), chess.WHITE if color == "white" else chess.BLACK)


def load(games_dir: Path, player_id: str, color: str) -> Tree:
    """The player's repertoire for ``color``, compiled ; :class:`repertoire.NotFound` if none."""
    text = repertoire.read(games_dir, player_id, color)
    return Tree(
        color,
        repertoire.version_of(text),
        _compiled(text, color),
        repertoire_chapters.by_position(text),
        repertoire_notes.by_move(text),
    )


# -- state -------------------------------------------------------------------


def state_path(games_dir: Path, player_id: str, color: str) -> Path:
    return repertoire.review_path(games_dir, player_id, color)


def _items(path: Path, tree: Tree) -> dict[str, dict]:
    """The stored items still asked by ``tree`` (the reconciliation)."""
    try:
        stored = json.loads(path.read_text(encoding="utf-8")).get("items", {})
    except FileNotFoundError:
        return {}
    asked = tree.questions
    return {epd: item for epd, item in stored.items() if epd in asked}


@contextmanager
def _updating(path: Path, tree: Tree) -> Iterator[dict[str, dict]]:
    """The reconciled items, written back with the repertoire's version."""
    with _atomic.locked(path):
        items = _items(path, tree)
        yield items
        state = {"repertoire": tree.version, "items": items}
        _atomic.write_json(path, state, mode=FILE_MODE)


def _blank() -> dict:
    return {
        "streak": 0,
        "streak_day": None,
        "missed_on": None,
        "mastered_on": None,
        "due": None,
        "attempts": 0,
        "misses": 0,
        "last": None,
    }


def _judge(item: dict, right: bool, day: date) -> str:
    """Record a verdict ; ``reset``, ``same_day``, ``counted`` or ``mastered``."""
    stamp = day.isoformat()
    item["attempts"] += 1
    item["last"] = stamp
    if not right:
        item["misses"] += 1
        tomorrow = (day + timedelta(days=1)).isoformat()
        item.update(streak=0, streak_day=None, mastered_on=None, missed_on=stamp, due=tomorrow)
        return "reset"
    if stamp in (item["streak_day"], item["missed_on"]):
        return "same_day"
    item["streak"] += 1
    item["streak_day"] = stamp
    if item["streak"] >= MASTERY:
        first = item["mastered_on"] is None
        item.update(mastered_on=item["mastered_on"] or stamp, due=None)
        return "mastered" if first else "counted"
    item["due"] = (day + timedelta(days=INTERVALS[item["streak"] - 1])).isoformat()
    return "counted"


def _status(item: dict | None, day: str) -> str:
    """``new``, ``due``, ``waiting`` or ``mastered``."""
    if item is None or item["attempts"] == 0:
        return "new"
    if item["mastered_on"] is not None:
        return "mastered"
    return "due" if item["due"] <= day else "waiting"


def overview(games_dir: Path, player_id: str, color: str, *, day: date | None = None) -> dict:
    """The queue of ``color`` : how many positions are new, due, waiting, mastered."""
    tree = load(games_dir, player_id, color)
    items = _items(state_path(games_dir, player_id, color), tree)
    stamp = (day or today()).isoformat()
    counts = _counts(tree.questions, items, stamp)
    waiting = [i["due"] for i in items.values() if _status(i, stamp) == "waiting"]
    chapters = []
    for name in tree.chapters.get(START, ()):
        mine = {q for q in tree.questions if tree.within(name, q)}
        chapters.append({"name": name, "positions": len(mine), **_counts(mine, items, stamp)})
    return {
        "color": color,
        "version": tree.version,
        "positions": len(tree.questions),
        **counts,
        "up_to_date": counts["new"] == counts["due"] == 0,
        "next_due": min(waiting, default=None),
        "chapters": chapters,
    }


def _counts(questions: set[str], items: dict, stamp: str) -> dict[str, int]:
    """How many of ``questions`` are new, due, waiting, mastered ; with their total."""
    counts = dict.fromkeys(("new", "due", "waiting", "mastered"), 0)
    for epd in questions:
        counts[_status(items.get(epd), stamp)] += 1
    return counts


# -- choosing the way --------------------------------------------------------


def _distance(tree: Tree, start: str, targets: set[str]) -> int | None:
    """Plies from ``start`` to the nearest target, each position visited once."""
    seen = {start}
    queue = deque([(start, 0)])
    while queue:
        epd, depth = queue.popleft()
        if epd in targets:
            return depth
        for after in tree.edges.get(epd, {}).values():
            if after not in seen:
                seen.add(after)
                queue.append((after, depth + 1))
    return None


def _toward(
    tree: Tree, epd: str, moves: Iterable[str], items: dict, day: str, chapter: str | None = None
) -> str:
    """Among ``moves`` from ``epd``, the one nearest a due, else a new, position (of ``chapter``)."""
    choices = sorted(moves)
    for wanted in ("due", "new"):
        targets = {
            q
            for q in tree.questions
            if _status(items.get(q), day) == wanted and tree.within(chapter, q)
        }
        reach = [
            (d, uci)
            for uci in choices
            if (d := _distance(tree, tree.edges[epd][uci], targets)) is not None
        ]
        if reach:
            return min(reach)[1]
    return choices[0]


# -- a step ------------------------------------------------------------------


def _parse(board: chess.Board, text: str) -> chess.Move:
    """A move in UCI or SAN, legal here ; :class:`ReviewRefused` otherwise."""
    try:
        move = chess.Move.from_uci(text)
    except ValueError:
        try:
            return board.parse_san(text)
        except ValueError as exc:
            raise ReviewRefused(f"Coup illisible ou illégal : « {text} »") from exc
    if move not in board.legal_moves:
        raise ReviewRefused(f"Coup illégal ici : « {text} »")
    return move


def _replay(tree: Tree, moves: list[str]) -> chess.Board:
    """The position after ``moves``, each one planned by the repertoire."""
    if len(moves) > MAX_PLIES:
        raise ReviewRefused(f"Trop de coups ({MAX_PLIES} au plus)")
    board = chess.Board()
    for text in moves:
        move = _parse(board, text)
        if move.uci() not in tree.edges.get(board.epd(), {}):
            raise ReviewRefused(f"« {text} » sort du répertoire : reprenez la ligne au début")
        board.push(move)
    return board


def _move(tree: Tree, board: chess.Board, uci: str) -> dict:
    """``uci``, ``san``, the ``fen`` it leads to and the study's ``comment`` and ``shapes`` of it."""
    move = chess.Move.from_uci(uci)
    after = board.copy(stack=False)
    after.push(move)
    shown = {"uci": uci, "san": board.san(move), "fen": after.fen()}
    return {**shown, **repertoire_notes.of_move(tree.notes, board, uci)}


def _reply(
    tree: Tree, board: chess.Board, items: dict, day: str, chapter: str | None
) -> dict | None:
    """The opponent's move, pushed on ``board`` ; ``None`` where the line (of ``chapter``) ends."""
    epd = board.epd()
    onward = tree.onward(chapter, epd)
    if tree.is_mine(epd) or not onward:
        return None
    uci = _toward(tree, epd, onward, items, day, chapter)
    shown = _move(tree, board, uci)
    board.push_uci(uci)
    return shown


def step(
    games_dir: Path,
    player_id: str,
    color: str,
    moves: list[str],
    move: str | None,
    *,
    day: date | None = None,
    chapter: str | None = None,
) -> dict:
    """Judge ``move`` after ``moves`` (``None`` : only the opponent's turn to play).

    The answer : ``judged`` (``None`` without a move, else ``right``, the
    ``expected`` moves in SAN, the ``outcome``, the position's ``status`` and
    the move ``tried`` with the position it led to, shown a moment on a miss),
    ``played`` (the move the line goes on with : the player's if right, else
    the planned one), ``reply`` (the opponent's, or ``None``), ``end``
    (nothing left to ask on this line), ``opening``, the name of the line
    once ``played`` and ``reply`` are on it (:func:`openings.of_board`), and
    ``chapters``, the study chapters of the lines still ahead of it.
    """
    tree = load(games_dir, player_id, color)
    if chapter is not None and chapter not in tree.chapters.get(START, ()):
        raise ReviewRefused(f"Chapitre inconnu dans ce répertoire : « {chapter} »")
    board = _replay(tree, moves)
    if not tree.within(chapter, board.epd()):
        raise ReviewRefused("Cette position sort du chapitre : reprenez la ligne au début")
    when = day or today()
    stamp = when.isoformat()
    path = state_path(games_dir, player_id, color)
    path.parent.mkdir(mode=repertoire.DIR_MODE, parents=True, exist_ok=True)
    with _updating(path, tree) as items:
        judged = played = None
        if move is not None:
            judged, played = _answer(tree, board, move, items, when, chapter)
        reply = _reply(tree, board, items, stamp, chapter)
        end = not tree.onward(chapter, board.epd())
    return {
        "judged": judged,
        "played": played,
        "reply": reply,
        "end": end,
        "opening": openings.of_board(board),
        "chapters": list(tree.chapters.get(board.epd(), ())),
    }


def _answer(
    tree: Tree, board: chess.Board, text: str, items: dict, when: date, chapter: str | None
) -> tuple[dict, dict]:
    """Judge the player's move and push the move the line goes on with.

    Judged on the whole repertoire ; ``expected`` and the way on keep to
    ``chapter``, and a right move leaving it is ``off_chapter`` : shown, then
    taken back, the player plays the chapter's.
    """
    epd = board.epd()
    if epd not in tree.edges:
        raise ReviewRefused("Fin de la ligne : plus rien à jouer ici")
    if not tree.is_mine(epd):
        raise ReviewRefused("Ce n'est pas à vous de jouer : demandez la réponse adverse")
    tried = _parse(board, text).uci()
    shown = _move(tree, board, tried)  # the position it led to : shown a moment on a miss (#399)
    planned = tree.edges[epd]
    right = tried in planned
    item = items.setdefault(epd, _blank())
    outcome = _judge(item, right, when)
    stamp = when.isoformat()
    onward = tree.onward(chapter, epd) or planned
    off_chapter = right and tried not in onward
    goes_on = (
        tried if right and not off_chapter else _toward(tree, epd, onward, items, stamp, chapter)
    )
    expected = sorted(board.san(chess.Move.from_uci(uci)) for uci in onward)
    judged = {
        "right": right,
        "expected": expected,
        "outcome": outcome,
        "status": _status(item, stamp),
        "streak": item["streak"],
        "needed": MASTERY,
        "tried": shown,
        "off_chapter": off_chapter,
    }
    played = _move(tree, board, goes_on)
    board.push_uci(goes_on)
    return judged, played
