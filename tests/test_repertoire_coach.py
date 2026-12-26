"""What the coach can say about a repertoire (#407, PR 3)."""

from __future__ import annotations

from pathlib import Path

import chess
import pytest

from palamede_chessboard import repertoire, repertoire_coach
from palamede_chessboard.players import registry

STUDY = """[Event "Caro-Kann"]
[ECO "B12"]
[Opening "Caro-Kann, avance"]
[Result "*"]

1. e4 c6 2. d4 d5 3. e5 { L'avance. } ( 3. f3? { Pas dans ce répertoire. } )
3... Bf5 ( 3... Bg4? { Trop tôt. } 4. f3 ) 4. Nf3 *

[Event "Caro-Kann"]
[ECO "B13"]
[Opening "Caro-Kann, échange"]
[Result "*"]

1. e4 c6 2. d4 d5 3. exd5 cxd5 4. Bd3 *
"""
# Two move orders to the same position : 1.d4 Nf6 2.c4 e6 and 1.c4 e6 2.d4 Nf6.
TRANSPOSED = """[Event "Transposition"]
[Result "*"]

1. d4 ( 1. c4 e6 2. d4 Nf6 3. g3 ) 1... Nf6 2. c4 e6 3. Nc3 ( 3. Nf3 ) *
"""


@pytest.fixture
def games_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.delenv(registry.REGISTRY_ENV, raising=False)
    registry.add_player(tmp_path, "stephane", kind="human")
    repertoire.write(tmp_path, "stephane", "white", STUDY, if_match=None)
    return tmp_path


def _fen(*sans: str) -> str:
    board = chess.Board()
    for san in sans:
        board.push_san(san)
    return board.fen()


def test_the_lines_are_numbered_and_named_where_they_end(games_dir: Path) -> None:
    got = repertoire_coach.chapters(games_dir, "stephane", "white")
    lines = got["lines"]
    assert [line["moves"] for line in lines] == [
        "1. e4 c6 2. d4 d5 3. e5 Bf5 4. Nf3",
        "1. e4 c6 2. d4 d5 3. e5 Bg4 4. f3",
        "1. e4 c6 2. d4 d5 3. f3",
        "1. e4 c6 2. d4 d5 3. exd5 cxd5 4. Bd3",
    ]
    # Each study chapter is named where its line ends, apart from the comment.
    assert [line["chapters"] for line in lines] == [["Caro-Kann"], [], [], ["Caro-Kann"]]
    assert lines[0]["end_comment"] == "" and "[%" not in lines[3]["end_comment"]
    assert got["truncated"] is False and got["review"]["color"] == "white"


def test_each_line_is_named_by_the_last_position_the_eco_table_knows(games_dir: Path) -> None:
    lines = repertoire_coach.chapters(games_dir, "stephane", "white")["lines"]
    assert [line["opening"]["name"] for line in lines] == [
        "Caro-Kann Defense: Advance Variation, Short Variation",
        "Caro-Kann Defense: Advance Variation",  # 4.f3 : unknown, the name before it
        "Caro-Kann Defense: Maróczy Variation",
        "Caro-Kann Defense: Exchange Variation",
    ]
    assert [line["opening"]["eco"] for line in lines] == ["B12", "B12", "B12", "B13"]


def test_explain_names_a_position_by_the_line_that_reaches_it(games_dir: Path) -> None:
    fen = _fen("e4", "c6", "d4", "d5", "e5", "Bg4", "f3")  # unknown to the table itself
    got = repertoire_coach.explain(games_dir, "stephane", "white", fen)
    assert got["opening"] == {"eco": "B12", "name": "Caro-Kann Defense: Advance Variation"}


def test_each_line_counts_the_player_s_positions_by_review_state(games_dir: Path) -> None:
    main = repertoire_coach.chapters(games_dir, "stephane", "white")["lines"][0]
    # White to move at the start, after 1…c6, after 2…d5, after 3…Bf5 : nothing reviewed yet.
    assert main["positions"] == main["new"] == 4
    assert main["due"] == main["waiting"] == main["mastered"] == 0


def test_explain_a_position_where_the_player_moves(games_dir: Path) -> None:
    got = repertoire_coach.explain(games_dir, "stephane", "white", _fen("e4", "c6", "d4", "d5"))
    assert got["in_repertoire"] is True and got["player_to_move"] is True
    roles = {m["san"]: (m["role"], m["glyph"]) for m in got["moves"]}
    assert roles == {"e5": ("repertoire", ""), "f3": ("avoid", "?"), "exd5": ("repertoire", "")}
    assert next(m for m in got["moves"] if m["san"] == "f3")["comment"] == "Pas dans ce répertoire."
    assert got["review"] == "new"


def test_explain_the_opponent_s_turn_and_its_trap(games_dir: Path) -> None:
    got = repertoire_coach.explain(
        games_dir, "stephane", "white", _fen("e4", "c6", "d4", "d5", "e5")
    )
    assert got["player_to_move"] is False and got["review"] is None  # not asked : not White's move
    assert got["comments"] == ["L'avance."]
    roles = {m["san"]: m["role"] for m in got["moves"]}
    assert roles == {"Bf5": "reply", "Bg4": "trap"}  # the opponent's mistake the line punishes
    # …e6 not played yet : no French chain (the pawn is still on e7).
    assert got["structures"] == []


def test_a_transposition_gathers_every_move_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(registry.REGISTRY_ENV, raising=False)
    registry.add_player(tmp_path, "stephane", kind="human")
    repertoire.write(tmp_path, "stephane", "white", TRANSPOSED, if_match=None)
    got = repertoire_coach.explain(tmp_path, "stephane", "white", _fen("d4", "Nf6", "c4", "e6"))
    assert got["transpositions"] == 2
    assert [m["san"] for m in got["moves"]] == ["Nc3", "Nf3", "g3"]
    # Named along the first move order (the main line, 1.d4), not 1.c4's.
    assert got["opening"] == {"eco": "A50", "name": "Indian Defense: Normal Variation"}


def test_a_position_out_of_the_repertoire_still_gets_its_structures(games_dir: Path) -> None:
    got = repertoire_coach.explain(
        games_dir, "stephane", "white", _fen("e4", "e6", "d4", "d5", "e5")
    )
    assert got["in_repertoire"] is False and got["transpositions"] == 0
    assert got["moves"] == [] and got["comments"] == [] and got["review"] is None
    assert [s["key"] for s in got["structures"]] == ["french_chain"]
    # Out of the repertoire : the position's own name, without a line to follow.
    assert got["opening"] == {"eco": "C02", "name": "French Defense: Advance Variation"}
    unknown = _fen("e4", "e6", "d4", "d5", "e5", "c5", "a3", "a6", "b3")
    assert repertoire_coach.explain(games_dir, "stephane", "white", unknown)["opening"] is None


def test_refusals(games_dir: Path) -> None:
    with pytest.raises(ValueError):
        repertoire_coach.explain(games_dir, "stephane", "white", "pas une position")
    with pytest.raises(repertoire.NotFound):
        repertoire_coach.explain(games_dir, "stephane", "black", chess.STARTING_FEN)
    with pytest.raises(repertoire.NotFound):
        repertoire_coach.chapters(games_dir, "stephane", "black")
