"""A real Lichess study into the repertoire (#373, step 3e, audit of the owner).

The fixture is synthetic and anonymous (no player, no study link) and holds
the five cases met in a real 35-chapter gamebook study :

1. a narrative chapter without moves, with a FEN ;
2. a counter-example : the blunder in the main line, the answer in a variation ;
3. a model game far past the opening, with clocks ;
4. chapters starting from a FEN : one continuing the trunk (placed before
   it in the file), one joining no position (an endgame) ;
5. comments in several blocks, arrows, squares and clock tags.
"""

from __future__ import annotations

import io
from pathlib import Path

import chess
import chess.pgn
import pytest

from palamede_chessboard import repertoire, study_tree
from palamede_chessboard import repertoire_review as review

STUDY = (Path(__file__).parent / "fixtures" / "lichess_study_gamebook.pgn").read_text()
TO_QD5 = ["e4", "c6", "d4", "d5", "Nc3", "dxe4", "Nxe4"]


@pytest.fixture
def stored(tmp_path: Path) -> repertoire.Summary:
    return repertoire.write(tmp_path, "stephane", "black", STUDY, if_match=None)


def _tree(tmp_path: Path) -> chess.pgn.Game:
    game = chess.pgn.read_game(io.StringIO(repertoire.read(tmp_path, "stephane", "black")))
    assert game is not None
    return game


def test_the_study_imports_whole(stored: repertoire.Summary) -> None:
    assert stored.imported == {
        "chapters": 6,
        "empty": 1,  # case 1 : the introduction, FEN and all
        "duplicates": 0,
        "truncated": 14,  # case 3 : the model game, 44 plies, cut at 30
        "unattached": ["chapitre 6 « Etude test: Finale »"],  # case 4 : no such position
    }


def test_a_fen_chapter_grafts_where_its_position_is_even_before_its_trunk(
    stored: repertoire.Summary, tmp_path: Path
) -> None:
    text = repertoire.read(tmp_path, "stephane", "black")
    # « Suite de l'avance » starts after 3...Bf5 and comes first in the file.
    assert "3... Bf5 4. Nf3" in text and "( 4. c3" in text
    assert "Plan solide." in text


def test_nothing_past_the_depth_and_no_clock_left(
    stored: repertoire.Summary, tmp_path: Path
) -> None:
    tree = _tree(tmp_path)
    assert max(node.ply() for node in study_tree.nodes(tree)) == repertoire.MAX_PLY
    text = repertoire.read(tmp_path, "stephane", "black")
    assert "[%clk" not in text  # case 5 : the technical tags go
    assert "[%cal Gc8f5]" in text and "[%csl Re5]" in text  # arrows and squares stay (#395)
    assert "Le fou sort avant e6." in text


def test_the_blunder_of_the_main_line_is_never_the_move_to_play(
    stored: repertoire.Summary, tmp_path: Path
) -> None:
    got = review.step(tmp_path, "stephane", "black", TO_QD5, "Qd5")
    assert got["judged"]["right"] is False
    assert got["judged"]["expected"] == ["Bf5", "Nd7"]  # « !? » stays a move to play


def test_the_blunder_s_sequel_is_not_reviewed(stored: repertoire.Summary, tmp_path: Path) -> None:
    tree = review.load(tmp_path, "stephane", "black")
    board = chess.Board()
    for san in [*TO_QD5, "Qd5", "Nc3"]:
        board.push_san(san)
    assert board.epd() not in tree.edges  # after 5.Nc3, nothing is asked


def test_the_depth_is_the_caller_s(tmp_path: Path) -> None:
    short = repertoire.write(tmp_path, "stephane", "black", STUDY, if_match=None, max_ply=10)
    assert short.imported["truncated"] > 14
    assert max(node.ply() for node in study_tree.nodes(_tree(tmp_path))) == 10


def test_a_fen_chapter_added_later_grafts_on_the_stored_tree(tmp_path: Path) -> None:
    first = repertoire.merge(
        tmp_path, "stephane", "black", "1. e4 c6 2. d4 d5 3. e5 Bf5 *\n", if_match=None
    )
    board = chess.Board()
    for san in ["e4", "c6", "d4", "d5", "e5", "Bf5"]:
        board.push_san(san)
    later = f'[FEN "{board.fen()}"]\n[SetUp "1"]\n\n4. Nf3 e6 *\n'
    added = repertoire.merge(tmp_path, "stephane", "black", later, if_match=first.version)
    assert added.imported["added"] == 2 and added.imported["unattached"] == []


def test_only_unattached_chapters_store_nothing(tmp_path: Path) -> None:
    endgame = '[FEN "8/8/4k3/8/8/4K3/4P3/8 w - - 0 1"]\n[SetUp "1"]\n\n1. Kd4 Kd6 *\n'
    with pytest.raises(repertoire.RepertoireError, match="Aucun chapitre ne part"):
        repertoire.write(tmp_path, "stephane", "black", endgame, if_match=None)
    assert not (tmp_path / repertoire.DIRNAME).exists()
