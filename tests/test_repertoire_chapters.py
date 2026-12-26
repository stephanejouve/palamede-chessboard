"""The study chapters of a repertoire, kept apart from the comments."""

from __future__ import annotations

import chess

from palamede_chessboard import repertoire, repertoire_chapters

STUDY = """[Event "Caro: Avance"]

1. e4 c6 2. d4 d5 3. e5 { L'avance. } Bf5 *

[Event "Caro: Echange"]

1. e4 c6 2. d4 d5 3. exd5 cxd5 *
"""


def _epd(*sans: str) -> str:
    board = chess.Board()
    for san in sans:
        board.push_san(san)
    return board.epd()


def _stored(text: str) -> str:
    return repertoire.prepare(text, max_ply=30).text


def test_a_position_has_the_chapters_of_every_line_through_it() -> None:
    chapters = repertoire_chapters.by_position(_stored(STUDY))
    assert chapters[chess.Board().epd()] == ("Caro: Avance", "Caro: Echange")
    assert chapters[_epd("e4", "c6", "d4", "d5", "e5")] == ("Caro: Avance",)
    assert chapters[_epd("e4", "c6", "d4", "d5", "exd5", "cxd5")] == ("Caro: Echange",)


def test_the_mark_is_not_part_of_the_comment_shown() -> None:
    game = repertoire.parse(_stored(STUDY))
    end = game.next().next().next().next().next().next()  # 3...Bf5
    assert repertoire_chapters.at(end, "") == ["Caro: Avance"]
    assert end.parent.comment.strip() == "L'avance."


def test_a_single_game_names_its_own_lines_by_its_headers_even_after_an_addition(
    tmp_path,
) -> None:
    single = '[Event "Ma Caro"]\n\n1. e4 c6 2. d4 d5 3. e5 ( 3. exd5 cxd5 ) Bf5 *\n'
    written = repertoire.write(tmp_path, "stephane", "black", single, if_match=None)
    added = '[Event "Panov"]\n\n1. e4 c6 2. c4 d5 *\n'
    repertoire.merge(tmp_path, "stephane", "black", added, if_match=written.version)
    chapters = repertoire_chapters.by_position(repertoire.read(tmp_path, "stephane", "black"))
    assert chapters[_epd("e4", "c6")] == ("Ma Caro", "Panov")
    assert chapters[_epd("e4", "c6", "d4", "d5", "exd5")] == ("Ma Caro",)
    assert chapters[_epd("e4", "c6", "c4", "d5")] == ("Panov",)


def test_a_merged_tree_s_event_is_not_a_chapter() -> None:
    game = repertoire.parse(_stored(STUDY))
    assert game.headers["Event"] == "Répertoire (2 chapitres)"
    assert repertoire_chapters.root_chapter(game) == ""


def test_a_transposition_gathers_the_chapters_of_both_move_orders() -> None:
    text = '[Event "Par d4"]\n\n1. d4 Nf6 2. c4 e6 *\n\n[Event "Par c4"]\n\n1. c4 e6 2. d4 Nf6 *\n'
    chapters = repertoire_chapters.by_position(_stored(text))
    assert chapters[_epd("d4", "Nf6", "c4", "e6")] == ("Par d4", "Par c4")


def test_an_old_plain_text_name_is_not_read_as_a_chapter() -> None:
    old = '[Event "Répertoire (2 chapitres)"]\n\n1. e4 c6 { B10 Caro-Kann } *\n'
    assert repertoire_chapters.by_position(old)[chess.Board().epd()] == ()
