"""Spaced review of the repertoire (#373, step 3b) : positions, schedule, choices."""

from __future__ import annotations

import json
import stat
from datetime import date, timedelta
from pathlib import Path

import chess
import pytest

from palamede_chessboard import repertoire
from palamede_chessboard import repertoire_review as review

DAY = date(2026, 12, 23)
# Black : 1.e4 c6 2.d4 d5, then two answers to 3.exd5.
BLACK = "1. e4 c6 2. d4 d5 3. exd5 cxd5 ( 3... Qxd5 ) *\n"
AFTER_E4 = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1"
AFTER_C6 = "rnbqkbnr/pp1ppppp/2p5/8/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2"


def _day(n: int) -> date:
    return DAY + timedelta(days=n)


def _store(games_dir: Path, text: str, color: str = "black", if_match: str | None = None) -> str:
    return repertoire.write(games_dir, "stephane", color, text, if_match=if_match).version


def _step(games_dir: Path, moves: list[str], move: str | None, n: int = 0, color: str = "black"):
    return review.step(games_dir, "stephane", color, moves, move, day=_day(n))


def _queue(games_dir: Path, n: int = 0, color: str = "black") -> dict:
    return review.overview(games_dir, "stephane", color, day=_day(n))


def test_a_line_is_played_from_the_start(tmp_path: Path) -> None:
    _store(tmp_path, BLACK)
    start = _step(tmp_path, [], None)
    assert start == {
        "judged": None,
        "played": None,
        "reply": {"uci": "e2e4", "san": "e4", "fen": AFTER_E4, "comment": "", "shapes": []},
        "end": False,
        "opening": {"eco": "B00", "name": "King's Pawn Game"},
        "chapters": [],
    }
    got = _step(tmp_path, ["e4"], "c6")  # SAN and UCI alike
    assert got["judged"]["right"] and got["judged"]["outcome"] == "counted"
    assert got["played"] == {
        "uci": "c7c6",
        "san": "c6",
        "fen": AFTER_C6,
        "comment": "",
        "shapes": [],
    }
    assert got["reply"]["san"] == "d4" and not got["end"]
    last = _step(tmp_path, ["e2e4", "c7c6", "d2d4", "d7d5", "e4d5"], "Qxd5")
    assert last["judged"]["right"] and last["judged"]["expected"] == ["Qxd5", "cxd5"]
    assert last["reply"] is None and last["end"]


def test_a_miss_shows_the_move_and_goes_on_with_it(tmp_path: Path) -> None:
    _store(tmp_path, BLACK)
    got = _step(tmp_path, ["e4"], "e5")
    assert got["judged"] == {
        "right": False,
        "expected": ["c6"],
        "outcome": "reset",
        "status": "waiting",
        "streak": 0,
        "needed": 3,
        # The move tried and where it led : the page shows it a moment, then
        # puts the position back and the player plays again (#399).
        "tried": {
            "uci": "e7e5",
            "san": "e5",
            "fen": "rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2",
            "comment": "",
            "shapes": [],
        },
        "off_chapter": False,
    }
    assert got["played"]["san"] == "c6" and got["reply"]["san"] == "d4"


def test_the_schedule_masters_after_three_days(tmp_path: Path) -> None:
    _store(tmp_path, BLACK)
    assert _queue(tmp_path)["new"] == 3
    assert _step(tmp_path, ["e4"], "c6", 0)["judged"]["outcome"] == "counted"
    assert _queue(tmp_path, 0)["next_due"] == _day(1).isoformat()  # 1 day
    assert _queue(tmp_path, 1)["due"] == 1
    assert _step(tmp_path, ["e4"], "c6", 1)["judged"]["outcome"] == "counted"
    assert _queue(tmp_path, 1)["next_due"] == _day(4).isoformat()  # then 3 days
    third = _step(tmp_path, ["e4"], "c6", 4)["judged"]
    assert (third["outcome"], third["status"], third["streak"]) == ("mastered", "mastered", 3)
    queue = _queue(tmp_path, 400)
    assert (queue["mastered"], queue["due"], queue["new"]) == (1, 0, 2)  # out of the queue


def test_a_miss_after_mastery_puts_it_back_for_tomorrow(tmp_path: Path) -> None:
    _store(tmp_path, BLACK)
    for n in (0, 1, 4):
        _step(tmp_path, ["e4"], "c6", n)
    assert _step(tmp_path, ["e4"], "c6", 9)["judged"]["outcome"] == "counted"  # stays mastered
    lost = _step(tmp_path, ["e4"], "d5", 10)["judged"]
    assert (lost["outcome"], lost["status"]) == ("reset", "waiting")
    assert _queue(tmp_path, 11)["due"] == 1


def test_no_second_count_the_same_day_nor_after_a_miss(tmp_path: Path) -> None:
    _store(tmp_path, BLACK)
    _step(tmp_path, ["e4"], "c6")
    assert _step(tmp_path, ["e4"], "c6")["judged"]["outcome"] == "same_day"
    _step(tmp_path, ["e4"], "c5", 1)
    again = _step(tmp_path, ["e4"], "c6", 1)["judged"]  # shown, then right : not learnt yet
    assert (again["outcome"], again["streak"]) == ("same_day", 0)
    assert _step(tmp_path, ["e4"], "c6", 2)["judged"]["streak"] == 1


# -- positions, not move orders (Admin, points 1 and 2) -----------------------

# White : the Queen's Gambit by two move orders, each with its own 3rd move.
TRANSPOSED = "1. d4 d5 ( 1... e6 2. c4 d5 3. Nf3 ) 2. c4 e6 3. Nc3 *\n"


def test_a_transposition_is_one_position_with_the_union_of_moves(tmp_path: Path) -> None:
    _store(tmp_path, TRANSPOSED, "white")
    # The start, after 1...d5, after 1...e6, and the Queen's Gambit reached twice.
    assert _queue(tmp_path, color="white")["positions"] == 4
    got = _step(tmp_path, ["d4", "e6", "c4", "d5"], "Nf3", color="white")
    assert got["judged"]["right"] and got["judged"]["expected"] == ["Nc3", "Nf3"]


def test_the_key_is_the_whole_position_not_only_the_pieces() -> None:
    # Same placement, White to move, but the kings have walked : no castling.
    text = "1. e4 e5 2. Nf3 ( 2. Ke2 Ke7 3. Ke1 Ke8 4. Nc3 ) 2... Nc6 *\n"
    tree = review.Tree("white", "v", review._compile(repertoire.parse(text), chess.WHITE))
    after_e5 = [epd for epd in tree.questions if epd.startswith("rnbqkbnr/pppp1ppp/")]
    assert len(after_e5) == 2  # « KQkq » and « - » apart
    planned = sorted(tuple(sorted(tree.edges[e])) for e in after_e5)
    assert planned == [("b1c3",), ("e1e2", "g1f3")]


def test_the_union_does_not_depend_on_the_order_of_the_lines() -> None:
    one = "1. d4 d5 ( 1... e6 2. c4 d5 3. Nf3 ) 2. c4 e6 3. Nc3 *\n"
    other = "1. d4 e6 ( 1... d5 2. c4 e6 3. Nc3 ) 2. c4 d5 3. Nf3 *\n"
    assert review._compile(repertoire.parse(one), chess.WHITE) == review._compile(
        repertoire.parse(other), chess.WHITE
    )


# -- a new import (Admin, point 3) --------------------------------------------


def test_a_new_import_keeps_the_progress_of_the_positions_still_there(tmp_path: Path) -> None:
    first = _store(tmp_path, "1. e4 c6 2. d4 d5 3. exd5 ( 3. e5 Bf5 ) 3... cxd5 *\n")
    _step(tmp_path, ["e4"], "c6")
    _step(tmp_path, ["e4", "c6", "d4", "d5", "e5"], "Bf5")
    # The 3.e5 line goes, 2.Nc3 comes.
    changed = "1. e4 c6 2. d4 ( 2. Nc3 d5 ) 2... d5 3. exd5 cxd5 *\n"
    second = _store(tmp_path, changed, if_match=first)
    queue = _queue(tmp_path)
    assert (queue["version"], queue["positions"], queue["waiting"], queue["new"]) == (
        second,
        4,
        1,
        3,
    )
    _step(tmp_path, [], None)  # any step writes the state back, reconciled
    state = json.loads(review.state_path(tmp_path, "stephane", "black").read_text())
    assert state["repertoire"] == second
    assert len(state["items"]) == 1  # the position after 3.e5 is gone


# -- refusals count for nothing (Admin, point 4) ------------------------------


@pytest.mark.parametrize(
    ("moves", "move", "said"),
    [
        (["e4"], "Ke7", "illisible ou illégal"),
        (["e4"], "e7e1", "illégal ici"),
        (["e4"], "zz", "illisible"),
        (["d4"], "d5", "sort du répertoire"),
        ([], "e4", "pas à vous de jouer"),
        (["e4", "c6", "d4", "d5", "exd5", "cxd5"], "Nc3", "Fin de la ligne"),
        (["e4"] * (review.MAX_PLIES + 1), None, "Trop de coups"),
    ],
    ids=["san-illegal", "uci-illegal", "illisible", "hors-chemin", "pas-son-tour", "fin", "trop"],
)
def test_a_step_refused_records_nothing(tmp_path: Path, moves: list, move, said: str) -> None:
    _store(tmp_path, BLACK)
    with pytest.raises(review.ReviewRefused, match=said):
        _step(tmp_path, moves, move)
    assert not review.state_path(tmp_path, "stephane", "black").exists()


def test_no_repertoire_no_review(tmp_path: Path) -> None:
    with pytest.raises(repertoire.NotFound):
        _queue(tmp_path)
    with pytest.raises(repertoire.NotFound):
        _step(tmp_path, [], None)


# -- ends and empty queues (Admin, point 5) -----------------------------------


def test_everything_mastered_is_up_to_date(tmp_path: Path) -> None:
    _store(tmp_path, "1. e4 c6 *\n")
    assert not _queue(tmp_path)["up_to_date"]
    for n in (0, 1, 4):
        _step(tmp_path, ["e4"], "c6", n)
    queue = _queue(tmp_path, 5)
    assert queue["up_to_date"] and queue["next_due"] is None and queue["mastered"] == 1


def test_asking_on_my_turn_without_a_move_changes_nothing(tmp_path: Path) -> None:
    _store(tmp_path, BLACK)
    got = _step(tmp_path, ["e4"], None)
    assert got == {
        "judged": None,
        "played": None,
        "reply": None,
        "end": False,
        "opening": {"eco": "B00", "name": "King's Pawn Game"},
        "chapters": [],
    }


def test_each_step_names_the_line_once_played_and_reply_are_on_it(tmp_path: Path) -> None:
    _store(tmp_path, BLACK)
    got = _step(tmp_path, ["e4"], "c6")  # 1…c6 then the reply 2.d4
    assert got["opening"] == {"eco": "B12", "name": "Caro-Kann Defense"}
    last = _step(tmp_path, ["e2e4", "c7c6", "d2d4", "d7d5", "e4d5"], "Qxd5")
    assert last["opening"] == {"eco": "B13", "name": "Caro-Kann Defense: Exchange Variation"}


def test_white_s_line_has_no_name_before_its_first_move(tmp_path: Path) -> None:
    _store(tmp_path, "1. e4 c6 2. d4 *\n", color="white")
    assert _step(tmp_path, [], None, color="white")["opening"] is None


# -- the reply leads to what is due (Admin, point 6) --------------------------

TWO_WAYS = "1. e4 c6 2. d4 d5 ( 2... e6 ) *\n\n1. d4 d5 2. c4 c6 *\n"


def test_the_reply_goes_where_a_position_is_due(tmp_path: Path) -> None:
    _store(tmp_path, TWO_WAYS)
    assert _step(tmp_path, [], None)["reply"]["san"] == "d4"  # all new : the first
    _step(tmp_path, ["e4"], "c6")
    _step(tmp_path, ["e4", "c6", "d4"], "c5")  # missed
    # Tomorrow both are due on the 1.e4 side ; the 1.d4 side is only new.
    assert _queue(tmp_path, 1)["due"] == 2
    assert _step(tmp_path, [], None, 1)["reply"]["san"] == "e4"


def test_with_nothing_due_the_reply_goes_to_a_new_position(tmp_path: Path) -> None:
    _store(tmp_path, TWO_WAYS)
    for n in (0, 1, 4):  # the 1.d4 side mastered, the 1.e4 side never seen
        _step(tmp_path, ["d4"], "d5", n)
        _step(tmp_path, ["d4", "d5", "c4"], "c6", n)
    assert _queue(tmp_path, 4)["due"] == 0
    assert _step(tmp_path, [], None, 4)["reply"]["san"] == "e4"
    # Everything mastered : up to date, the line still plays (the first way).
    for n in (4, 5, 8):
        _step(tmp_path, ["e4"], "c6", n)
        _step(tmp_path, ["e4", "c6", "d4"], "d5", n)
    assert _queue(tmp_path, 8)["up_to_date"]
    assert _step(tmp_path, [], None, 8)["reply"]["san"] == "d4"


def test_the_way_after_a_miss_leads_to_what_is_due(tmp_path: Path) -> None:
    # Two planned moves : the miss goes on with the one leading to a due position.
    text = "1. e4 c6 ( 1... e5 2. Nf3 Nc6 ) 2. d4 d5 *\n"
    _store(tmp_path, text)
    _step(tmp_path, ["e4", "e5", "Nf3"], "a6")  # Nc6 missed : due tomorrow
    got = _step(tmp_path, ["e4"], "a5", 1)
    assert got["played"]["san"] == "e5" and got["reply"]["san"] == "Nf3"


# -- storage -------------------------------------------------------------------


def test_the_state_is_private_and_goes_with_the_repertoire(tmp_path: Path) -> None:
    version = _store(tmp_path, BLACK)
    _step(tmp_path, ["e4"], "c6")
    path = review.state_path(tmp_path, "stephane", "black")
    assert stat.S_IMODE(path.stat().st_mode) == review.FILE_MODE
    repertoire.delete(tmp_path, "stephane", "black", if_match=version)
    assert not path.exists()


def test_adding_to_the_repertoire_keeps_the_review_progress(tmp_path: Path) -> None:
    # Step 3d : a file added later keeps what was learnt on the positions kept.
    first = repertoire.merge(tmp_path, "stephane", "black", "1. e4 c6 2. d4 d5 *\n", if_match=None)
    _step(tmp_path, ["e4"], "c6")
    repertoire.merge(
        tmp_path, "stephane", "black", "1. e4 c6 2. Nc3 d5 *\n", if_match=first.version
    )
    queue = _queue(tmp_path)
    assert (queue["positions"], queue["waiting"], queue["new"]) == (3, 1, 2)


TWO_CHAPTERS = """[Event "Caro: Avance"]

1. e4 c6 2. d4 d5 3. e5 Bf5 *

[Event "Caro: Echange"]

1. e4 c6 2. d4 d5 3. exd5 cxd5 *
"""


def test_each_step_names_the_study_chapters_still_ahead(tmp_path: Path) -> None:
    _store(tmp_path, TWO_CHAPTERS)
    assert _step(tmp_path, [], None)["chapters"] == ["Caro: Avance", "Caro: Echange"]
    # After 3.exd5 (or 3.e5) : one chapter left, the line's own.
    after = _step(tmp_path, ["e4", "c6", "d4"], "d5")
    left = {"e4d5": ["Caro: Echange"], "e4e5": ["Caro: Avance"]}[after["reply"]["uci"]]
    assert after["chapters"] == left


# -- one chapter (#147, step 2b) -----------------------------------------------

# White's study : 3.e5 (Avance) and 3.exd5 (Echange) after the same start.
WHITE_TWO = """[Event "Avance"]

1. e4 c6 2. d4 d5 3. e5 Bf5 4. Nf3 *

[Event "Echange"]

1. e4 c6 2. d4 d5 3. exd5 cxd5 4. Bd3 *
"""


def _white(tmp_path: Path, moves: list[str], move: str | None, chapter: str | None, n: int = 0):
    return review.step(tmp_path, "stephane", "white", moves, move, day=_day(n), chapter=chapter)


def test_the_queue_is_also_given_chapter_by_chapter(tmp_path: Path) -> None:
    _store(tmp_path, WHITE_TWO, color="white")
    queue = review.overview(tmp_path, "stephane", "white", day=_day(0))
    assert [c["name"] for c in queue["chapters"]] == ["Avance", "Echange"]
    # White to move at the start, after 1…c6 and 2…d5 (shared), then each
    # chapter's own : after 3…Bf5 (4.Nf3), after 3…cxd5 (4.Bd3).
    assert [(c["positions"], c["new"]) for c in queue["chapters"]] == [(4, 4), (4, 4)]
    assert queue["positions"] == 5


def test_a_chapter_review_asks_and_ends_on_the_chapter_s_line(tmp_path: Path) -> None:
    _store(tmp_path, WHITE_TWO, color="white")
    got = _white(tmp_path, ["e4", "c6", "d4", "d5"], "exd5", "Echange")
    assert got["judged"]["right"] and not got["judged"]["off_chapter"]
    assert got["judged"]["expected"] == ["exd5"]  # the chapter's move only
    assert got["reply"]["san"] == "cxd5" and got["chapters"] == ["Echange"]
    last = _white(tmp_path, ["e4", "c6", "d4", "d5", "exd5", "cxd5"], "Bd3", "Echange")
    assert last["end"] and last["reply"] is None


def test_a_right_move_leaving_the_chapter_counts_but_is_taken_back(tmp_path: Path) -> None:
    _store(tmp_path, WHITE_TWO, color="white")
    got = _white(tmp_path, ["e4", "c6", "d4", "d5"], "e5", "Echange")
    judged = got["judged"]
    assert judged["right"] and judged["off_chapter"] and judged["outcome"] == "counted"
    assert judged["expected"] == ["exd5"] and judged["tried"]["san"] == "e5"
    # The way on is the chapter's : the page takes 3.e5 back and the player plays 3.exd5.
    assert got["played"]["san"] == "exd5"


def test_the_reply_keeps_to_the_chapter(tmp_path: Path) -> None:
    text = '[Event "Slave"]\n\n1. d4 d5 2. c4 c6 *\n\n[Event "Gambit"]\n\n1. d4 d5 2. c4 dxc4 *\n'
    _store(tmp_path, text, color="white")
    for n in range(3):  # whatever is due, the reply stays in the chapter
        got = _white(tmp_path, ["d4", "d5"], "c4", "Gambit", n)
        assert got["reply"]["san"] == "dxc4"


@pytest.mark.parametrize(
    ("moves", "chapter", "said"),
    [
        ([], "Inconnu", "Chapitre inconnu"),
        (["e4", "c6", "d4", "d5", "e5"], "Echange", "sort du chapitre"),
    ],
    ids=["inconnu", "hors-chapitre"],
)
def test_a_chapter_refused_records_nothing(
    tmp_path: Path, moves: list, chapter: str, said: str
) -> None:
    _store(tmp_path, WHITE_TWO, color="white")
    with pytest.raises(review.ReviewRefused, match=said):
        _white(tmp_path, moves, None, chapter)
    assert not review.state_path(tmp_path, "stephane", "white").exists()


def test_without_a_chapter_nothing_changes(tmp_path: Path) -> None:
    _store(tmp_path, WHITE_TWO, color="white")
    got = _white(tmp_path, ["e4", "c6", "d4", "d5"], "e5", None)
    assert got["judged"]["right"] and not got["judged"]["off_chapter"]
    assert got["judged"]["expected"] == ["e5", "exd5"] and got["played"]["san"] == "e5"


# -- the study's notes on each move (#147, decision of the owner, 28/12) --------

NOTED = """1. e4 c6 2. d4 d5 3. e5 { [%cal Gc8f5] L'avance : le fou sort avant e6. }
3... Bf5 { Le bon fou dehors. } 4. Nf3 *
"""


def test_each_move_carries_the_study_s_comment_and_shapes(tmp_path: Path) -> None:
    _store(tmp_path, NOTED)
    got = _step(tmp_path, ["e4", "c6", "d4"], "d5")  # 2…d5, then the reply 3.e5
    assert got["played"]["comment"] == "" and got["played"]["shapes"] == []
    reply = got["reply"]
    assert reply["san"] == "e5"
    assert reply["comment"] == "L'avance : le fou sort avant e6."  # without its [%cal]
    assert reply["shapes"] == [{"orig": "c8", "dest": "f5", "brush": "green"}]
    mine = _step(tmp_path, ["e4", "c6", "d4", "d5", "e5"], "Bf5")
    assert mine["played"]["comment"] == "Le bon fou dehors." and mine["played"]["shapes"] == []


def test_a_transposition_gathers_the_notes_of_each_move_order(tmp_path: Path) -> None:
    # 3.Nc3 reached by 1.d4 … 2.c4 and by 1.c4 … 2.d4 : the same move, two notes.
    text = (
        "1. d4 ( 1. c4 e6 2. d4 Nf6 3. Nc3 { Par c4. } ) 1... Nf6 2. c4 e6 "
        "3. Nc3 { Par d4. [%csl Gd5] } *\n"
    )
    _store(tmp_path, text, color="white")
    got = review.step(tmp_path, "stephane", "white", ["d4", "Nf6", "c4", "e6"], "Nc3", day=_day(0))
    said = got["played"]["comment"]
    assert "Par d4." in said and "Par c4." in said
    assert got["played"]["shapes"] == [{"orig": "d5", "brush": "green"}]
