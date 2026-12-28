"""The repertoire as a tree to read (#407, PR 1)."""

from __future__ import annotations

import chess
import pytest

from palamede_chessboard import repertoire_tree

# White's repertoire : 3.e5 with a counter-example of White's (3.f3?) and an
# opponent's mistake (3...Bg4?) that the line punishes.
WHITE = """[Event "Caro-Kann"]
[Result "*"]

{ Le Caro-Kann. [%csl Gd5] } 1. e4 c6 2. d4 d5
3. e5 { [%cal Gc8f5] L'avance. [%clk 0:05:00] } ( 3. f3? { Le Fantasy : pas dans ce répertoire. } )
3... Bf5 ( 3... Bg4? { Trop tôt. } 4. f3 ) 4. Nf3 *
"""


@pytest.fixture
def tree() -> dict:
    return repertoire_tree.tree(WHITE, "white")


def test_the_root_is_the_start_with_its_own_comment_and_squares(tree: dict) -> None:
    assert tree["fen"] == chess.STARTING_FEN
    assert tree["comment"] == "Le Caro-Kann."
    assert tree["shapes"] == [{"orig": "d5", "brush": "green"}]
    assert [c["san"] for c in tree["children"]] == ["e4"]


def _walk(tree: dict, *sans: str) -> dict:
    node = tree
    for san in sans:
        node = next(c for c in node["children"] if c["san"] == san)
    return node


def test_each_move_carries_its_position_comment_and_arrows(tree: dict) -> None:
    e5 = _walk(tree, "e4", "c6", "d4", "d5", "e5")
    assert e5["uci"] == "e4e5"
    board = chess.Board()
    for san in ("e4", "c6", "d4", "d5", "e5"):
        board.push_san(san)
    assert e5["fen"] == board.fen()
    # The commands are gone from the text : the arrow is a shape, the clock nothing.
    assert e5["comment"] == "L'avance."
    assert e5["shapes"] == [{"orig": "c8", "dest": "f5", "brush": "green"}]


def test_the_main_line_comes_first_then_the_variations(tree: dict) -> None:
    d5 = _walk(tree, "e4", "c6", "d4", "d5")
    assert [c["san"] for c in d5["children"]] == ["e5", "f3"]
    e5 = _walk(tree, "e4", "c6", "d4", "d5", "e5")
    assert [c["san"] for c in e5["children"]] == ["Bf5", "Bg4"]
    assert [c["san"] for c in _walk(tree, "e4", "c6", "d4", "d5", "e5", "Bg4")["children"]] == [
        "f3"
    ]


def test_a_counter_example_is_the_repertoire_side_s_own_mistake(tree: dict) -> None:
    f3 = _walk(tree, "e4", "c6", "d4", "d5", "f3")
    assert (f3["glyph"], f3["avoid"]) == ("?", True)
    assert f3["comment"] == "Le Fantasy : pas dans ce répertoire."
    # The opponent's mistake is not one : the line punishes it (4.f3).
    bg4 = _walk(tree, "e4", "c6", "d4", "d5", "e5", "Bg4")
    assert (bg4["glyph"], bg4["avoid"]) == ("?", False)
    assert _walk(tree, "e4")["glyph"] == "" and _walk(tree, "e4")["avoid"] is False


def test_the_same_pgn_read_for_black_turns_the_counter_examples() -> None:
    black = repertoire_tree.tree(WHITE, "black")
    assert _walk(black, "e4", "c6", "d4", "d5", "f3")["avoid"] is False
    assert _walk(black, "e4", "c6", "d4", "d5", "e5", "Bg4")["avoid"] is True


@pytest.mark.parametrize(
    ("nags", "symbol"),
    [
        ({1}, "!"),
        ({2}, "?"),
        ({3}, "!!"),
        ({4}, "??"),
        ({5}, "!?"),
        ({6}, "?!"),
        ({18}, ""),
        (set(), ""),
    ],
)
def test_the_glyph_of_the_usual_annotations(nags: set[int], symbol: str) -> None:
    assert repertoire_tree.glyph(nags) == symbol


def test_clean_drops_every_command_and_collapses_spaces() -> None:
    assert (
        repertoire_tree.clean(" [%cal Ge2e4] Bon [%eval 0.3]  coup [%clk 1:00:00] ") == "Bon coup"
    )


def test_a_text_without_a_game_is_refused() -> None:
    with pytest.raises(ValueError):
        repertoire_tree.tree("", "white")


def test_each_position_known_to_the_eco_table_carries_its_name(tree: dict) -> None:
    assert tree["opening"] is None  # the start : no opening yet
    advance = _walk(tree, "e4", "c6", "d4", "d5", "e5")["opening"]
    assert advance == {"eco": "B12", "name": "Caro-Kann Defense: Advance Variation"}
    # 3…Bg4? 4.f3 : unknown to the table, the viewer keeps the last name met.
    assert _walk(tree, "e4", "c6", "d4", "d5", "e5", "Bg4", "f3")["opening"] is None


def test_a_single_game_names_its_ends_of_line_by_its_title(tree: dict) -> None:
    assert _walk(tree, "e4", "c6", "d4", "d5", "e5", "Bf5", "Nf3")["chapters_ending"] == [
        "Caro-Kann"
    ]
    assert _walk(tree, "e4", "c6", "d4", "d5", "f3")["chapters_ending"] == ["Caro-Kann"]
    assert _walk(tree, "e4", "c6", "d4", "d5", "e5")["chapters_ending"] == []  # not an end
    assert tree["chapters_ending"] == []
