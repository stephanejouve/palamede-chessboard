"""Pawn structures of a position, and their typical plans (#407, PR 2).

Deterministic, from the pawns alone : no engine, no guess. Each structure
is a rule on the two pawn masks of the FEN, written for the side that
« owns » it (White) ; the same rule read on the mirrored board finds it
for Black, its squares named from Black's side (``d4`` becomes ``d5``).

A structure says what to play for : its typical plans, for its owner and
for the opponent. The coach (#265, PR 3) uses them to explain a position
of the repertoire ; they are teaching material, not an evaluation.

The structures (owner = the side the rule is written for) :

* ``iqp`` : isolated queen's pawn (d-pawn, no c- nor e-pawn).
* ``hanging_pawns`` : c- and d-pawns side by side on the 4th rank, no b-
  nor e-pawn.
* ``carlsbad`` : the Queen's Gambit exchange structure (owner : the side
  without its c-pawn, who plays the minority attack) ; the Caro-Kann
  exchange is its mirror, for Black.
* ``french_chain`` : the chain d4-e5 against e6-d5 (French, Caro-Kann
  advance).
* ``tartakower`` : doubled f-pawns f2-f3 (f7-f6 for Black) without an
  e-pawn, as after the Caro-Kann's …exf6.
* ``stonewall`` : c3-d4-e3-f4.
* ``maroczy`` : c4-e4 without a d-pawn, against an opponent without its
  c-pawn (the Sicilian's Maroczy bind).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import chess

SIDES = {chess.WHITE: "white", chess.BLACK: "black"}
NAMES = {"white": "Blancs", "black": "Noirs"}


def _pawn(board: chess.Board, color: chess.Color, square: str) -> bool:
    return board.piece_at(chess.parse_square(square)) == chess.Piece(chess.PAWN, color)


def _any(board: chess.Board, color: chess.Color, file: str) -> bool:
    """Whether ``color`` has a pawn on ``file`` (``"a"`` … ``"h"``)."""
    squares = chess.SquareSet(chess.BB_FILES[ord(file) - ord("a")])
    return bool(board.pieces(chess.PAWN, color) & squares)


def _iqp(b: chess.Board) -> bool:
    return _pawn(b, True, "d4") and not _any(b, True, "c") and not _any(b, True, "e")


def _hanging(b: chess.Board) -> bool:
    side = _pawn(b, True, "c4") and _pawn(b, True, "d4")
    return side and not _any(b, True, "b") and not _any(b, True, "e")


def _carlsbad(b: chess.Board) -> bool:
    mine = (
        _pawn(b, True, "d4")
        and not _any(b, True, "c")
        and _any(b, True, "b")
        and _any(b, True, "e")
    )
    theirs = _pawn(b, False, "d5") and _any(b, False, "c") and not _any(b, False, "e")
    return mine and theirs


def _french_chain(b: chess.Board) -> bool:
    return all(
        (_pawn(b, True, "d4"), _pawn(b, True, "e5"), _pawn(b, False, "d5"), _pawn(b, False, "e6"))
    )


def _tartakower(b: chess.Board) -> bool:
    return _pawn(b, True, "f2") and _pawn(b, True, "f3") and not _any(b, True, "e")


def _stonewall(b: chess.Board) -> bool:
    return all(_pawn(b, True, s) for s in ("c3", "d4", "e3", "f4"))


def _maroczy(b: chess.Board) -> bool:
    mine = _pawn(b, True, "c4") and _pawn(b, True, "e4") and not _any(b, True, "d")
    return mine and not _any(b, False, "c") and _any(b, False, "d")


@dataclass(frozen=True)
class Structure:
    """A structure : its rule (for White), its name and plans, squares from White's side.

    ``{d4}``-style fields in the texts are squares, renamed for Black.
    """

    key: str
    rule: Callable[[chess.Board], bool]
    name: str
    owner_plans: tuple[str, ...]
    opponent_plans: tuple[str, ...]


STRUCTURES: tuple[Structure, ...] = (
    Structure(
        "iqp",
        _iqp,
        "Pion isolé en {d4} (PDI)",
        (
            "Jouer avec les pièces : l'activité compense la faiblesse du pion.",
            "Attaque sur le roque, souvent avec un cavalier en {e5}.",
            "Poussée de rupture {d4}-{d5} au bon moment.",
        ),
        (
            "Bloquer le pion : un cavalier en {d5}.",
            "Échanger les pièces : en finale, le pion isolé devient une cible.",
            "Viser le pion avec les tours sur la colonne d.",
        ),
    ),
    Structure(
        "hanging_pawns",
        _hanging,
        "Pions pendants en {c4} et {d4}",
        (
            "Garder les pions côte à côte et jouer sur leur espace.",
            "Pousser l'un d'eux ({d4}-{d5} ou {c4}-{c5}) quand la poussée gagne du terrain.",
        ),
        (
            "Les attaquer de face pour les forcer à avancer.",
            "Une fois l'un d'eux avancé, bloquer la case devant l'autre.",
        ),
    ),
    Structure(
        "carlsbad",
        _carlsbad,
        "Structure Carlsbad",
        (
            "Attaque de minorité : {b2}-{b4}-{b5} contre le pion {c6}.",
            "Ou rupture centrale {e3}-{e4}, préparée par f3.",
        ),
        (
            "Jeu à l'aile roi, cavalier vers {e4}.",
            "Réponse à l'attaque de minorité en gardant la colonne c sous contrôle.",
        ),
    ),
    Structure(
        "french_chain",
        _french_chain,
        "Chaîne de pions {d4}-{e5} contre {e6}-{d5}",
        (
            "Espace à l'aile roi : attaque avec {f4}-{f5}.",
            "Tenir la base {d4}, souvent par c3 et les pièces.",
        ),
        (
            "Attaquer la base : …c5 contre {d4}.",
            "Attaquer la tête : …f6 contre {e5}.",
            "Jouer à l'aile dame, où la chaîne pointe à l'opposé.",
        ),
    ),
    Structure(
        "tartakower",
        _tartakower,
        "Pions doublés {f2}-{f3} (structure Tartakower)",
        (
            "Les pions f couvrent le roi : roque souvent du côté opposé ou roi au centre.",
            "Jeu actif des pièces et de la colonne g.",
        ),
        (
            "Majorité à l'aile dame : la créer et la pousser.",
            "Viser la finale, où la structure pèse sur son propriétaire.",
        ),
    ),
    Structure(
        "stonewall",
        _stonewall,
        "Stonewall ({c3}-{d4}-{e3}-{f4})",
        (
            "Cavalier en {e5}, solidement appuyé.",
            "Attaque à l'aile roi, tour par f3 vers h3.",
        ),
        (
            "Occuper la case faible {e4} par un cavalier.",
            "Échanger le fou de cases noires, dernier défenseur des cases faibles.",
            "Rupture …c5 contre la base.",
        ),
    ),
    Structure(
        "maroczy",
        _maroczy,
        "Étau de Maroczy ({c4}-{e4})",
        (
            "Contrôler {d5} et étouffer les ruptures adverses.",
            "Avantage d'espace : éviter les échanges qui le dissipent.",
        ),
        (
            "Préparer les ruptures …b5 ou …f5.",
            "Échanger des pièces pour respirer.",
        ),
    ),
)


def _named(text: str, owner: chess.Color) -> str:
    """``text`` with its ``{square}`` fields, seen from ``owner``'s side."""
    squares = {f"{f}{r}" for f in "abcdefgh" for r in "12345678"}
    out = text
    for square in squares:
        field = "{" + square + "}"
        if field in out:
            shown = square if owner == chess.WHITE else f"{square[0]}{9 - int(square[1])}"
            out = out.replace(field, shown)
    return out


def _found(structure: Structure, owner: chess.Color) -> dict:
    side, other = SIDES[owner], SIDES[not owner]
    return {
        "key": structure.key,
        "name": _named(structure.name, owner),
        "owner": side,
        "plans": {
            side: [_named(p, owner) for p in structure.owner_plans],
            other: [_named(p, owner) for p in structure.opponent_plans],
        },
    }


def structures(fen: str) -> list[dict]:
    """The structures of ``fen``'s position : White's first, then Black's, in table order.

    Each : ``{"key", "name", "owner": "white"|"black", "plans": {"white": […], "black": […]}}``.

    Raises:
        ValueError: ``fen`` is not a position.
    """
    board = chess.Board(fen)
    mirrored = board.mirror()
    found = [_found(s, chess.WHITE) for s in STRUCTURES if s.rule(board)]
    return found + [_found(s, chess.BLACK) for s in STRUCTURES if s.rule(mirrored)]
