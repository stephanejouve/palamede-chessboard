"""Training on a passage of a game (#376, step 3 ; the engine of #373's review).

The player picks a side and a passage of a finished game, ``[start, end)`` in
plies (ply ``p`` is the position before the ``p``-th move, 0 the root). The
server plays the other side's moves of the game ; the player has to find
theirs. A move is judged against the game's : the right one, and the game
goes on with the opponent's reply ; another one is refused and the move
expected is told, the player plays it and goes on (owner, 14/12).

Stateless : each step says the position the player answers (``ply``) and the
game is the reference, so nothing is stored here ; the route keeps the
attempts and the mastery of each passage in :mod:`.drill_progress` (#376,
step 3, PR 2). Only the squares are compared : the viewer sends a queen for
every promotion, the game may have taken a knight.
"""

from __future__ import annotations

import chess

from palamede_chessboard.chessboard_state import GameState

SIDES = {"white": chess.WHITE, "black": chess.BLACK}


class DrillRefused(ValueError):
    """A step that cannot be judged ; the message is for the player, in French."""


def _moves(state: GameState) -> list[chess.Move]:
    board = state.board.root()
    moves = []
    for san in state.san_history:
        move = board.parse_san(san)
        moves.append(move)
        board.push(move)
    return moves


def _to_move(state: GameState, ply: int) -> bool:
    """The side to move at ``ply`` : the root's, then alternately."""
    root = state.board.root().turn
    return root if ply % 2 == 0 else not root


def _move(state: GameState, moves: list[chess.Move], ply: int) -> dict:
    return {"ply": ply, "san": state.san_history[ply], "uci": moves[ply].uci()}


def passage(state: GameState, side: str, start: int, end: int) -> list[chess.Move]:
    """The game's moves, once the passage is one the player can train on."""
    if side not in SIDES:
        raise DrillRefused("Camp inconnu : white ou black")
    moves = _moves(state)
    if not 0 <= start < end <= len(moves):
        raise DrillRefused(
            f"Passage invalide : début avant la fin, entre 0 et {len(moves)} demi-coups"
        )
    if all(_to_move(state, ply) != SIDES[side] for ply in range(start, end)):
        raise DrillRefused("Aucun coup de ce camp dans le passage")
    return moves


def _judged(state: GameState, moves: list[chess.Move], side: str, ply: int, uci: str) -> bool:
    """Whether ``uci`` is the game's move at ``ply`` ; refused if not the player's turn."""
    if _to_move(state, ply) != SIDES[side]:
        raise DrillRefused("Ce n'est pas à vous de jouer à ce coup du passage")
    try:
        given = chess.Move.from_uci(uci)
    except ValueError as exc:
        raise DrillRefused("Coup illisible : notation UCI attendue, par exemple e2e4") from exc
    expected = moves[ply]
    return (given.from_square, given.to_square) == (expected.from_square, expected.to_square)


def step(
    state: GameState, side: str, start: int, end: int, ply: int, uci: str | None = None
) -> dict:
    """One step of the training.

    Without ``uci``, the passage starts (``ply`` must be ``start``) : the
    opponent's first move comes back if it is theirs to play. With ``uci``,
    the player's move at ``ply`` is judged : wrong, ``correct`` is false, the
    expected move is told and ``ply`` stays ; right, the opponent's reply
    comes back if the passage goes on. ``ply`` is then the position the
    player answers next, ``done`` once the passage is over.
    """
    moves = passage(state, side, start, end)
    if uci is None:
        if ply != start:
            raise DrillRefused("Sans coup, seul le début du passage se demande")
        cursor, played = start, None
    else:
        if not start <= ply < end:
            raise DrillRefused("Ce coup est hors du passage")
        if not _judged(state, moves, side, ply, uci):
            expected = _move(state, moves, ply)
            return {
                "correct": False,
                "expected": expected,
                "reply": None,
                "ply": ply,
                "done": False,
            }
        cursor, played = ply + 1, _move(state, moves, ply)
    reply = None
    if cursor < end and _to_move(state, cursor) != SIDES[side]:
        reply = _move(state, moves, cursor)
        cursor += 1
    correct = None if uci is None else True
    return {
        "correct": correct,
        "expected": played,
        "reply": reply,
        "ply": cursor,
        "done": cursor >= end,
    }
