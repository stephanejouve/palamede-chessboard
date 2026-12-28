"""Per-player repertoire storage (#373, step 1 ; chapters merged, step 3a) : validation,
versions, files."""

from __future__ import annotations

import stat
from pathlib import Path

import pytest

from palamede_chessboard import repertoire

CHAPTER = """[Event "Caro-Kann, echange"]
[Result "*"]

1. e4 c6 2. d4 d5 3. exd5 cxd5 4. Bd3 Nc6 5. c3 Nf6 6. Bf4 ( 6. h3 g6 ) 6... Bg4
7. Qb3 Qd7 ( 7... Na5 8. Qa4+ ) *
"""


def test_chapter_counts_its_lines_and_positions(tmp_path: Path) -> None:
    summary = repertoire.write(tmp_path, "stephane", "black", CHAPTER, if_match=None)
    assert (summary.color, summary.lines, summary.positions) == ("black", 3, 18)
    assert summary.version == repertoire.version_of(CHAPTER)
    assert repertoire.read(tmp_path, "stephane", "black") == CHAPTER


def test_overview_is_null_per_absent_colour(tmp_path: Path) -> None:
    assert repertoire.overview(tmp_path, "stephane") == {"white": None, "black": None}
    repertoire.write(tmp_path, "stephane", "black", CHAPTER, if_match=None)
    colors = repertoire.overview(tmp_path, "stephane")
    assert colors["white"] is None
    assert colors["black"] is not None and colors["black"]["lines"] == 3


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ("", "Aucune partie"),
        ("1. e4 e5 2. Ke3 *", "illisible"),
        ('[FEN "8/8/8/8/8/8/8/K6k w - - 0 1"]\n[SetUp "1"]\n\n1. Kb1 *', "position initiale"),
        ('[Event "vide"]\n\n*', "aucun coup"),
        ("1. e4 " + "{" + "x" * repertoire.MAX_BYTES + "} *", "trop long"),
    ],
    ids=["vide", "coup-illegal", "fen", "sans-coup", "trop-long"],
)
def test_invalid_pgn_is_refused_and_nothing_written(tmp_path: Path, text: str, said: str) -> None:
    with pytest.raises(repertoire.RepertoireError, match=said):
        repertoire.write(tmp_path, "stephane", "white", text, if_match=None)
    assert not (tmp_path / repertoire.DIRNAME).exists()


def test_replacing_needs_the_version_read(tmp_path: Path) -> None:
    first = repertoire.write(tmp_path, "stephane", "black", CHAPTER, if_match=None)
    changed = CHAPTER.replace("( 6. h3 g6 )", "( 6. h3 g6 ) ( 6. Nf3 Bg4 )")
    with pytest.raises(repertoire.VersionRequired):
        repertoire.write(tmp_path, "stephane", "black", changed, if_match=None)
    with pytest.raises(repertoire.StaleVersion):
        repertoire.write(tmp_path, "stephane", "black", changed, if_match="0" * 16)
    second = repertoire.write(tmp_path, "stephane", "black", changed, if_match=first.version)
    assert second.lines == 4
    # The other device, still holding the first version, is refused.
    with pytest.raises(repertoire.StaleVersion):
        repertoire.write(tmp_path, "stephane", "black", CHAPTER, if_match=first.version)
    assert repertoire.read(tmp_path, "stephane", "black") == changed


def test_creating_with_a_version_is_stale(tmp_path: Path) -> None:
    with pytest.raises(repertoire.StaleVersion):
        repertoire.write(tmp_path, "stephane", "black", CHAPTER, if_match="abc")


def test_delete_needs_the_version_and_an_existing_colour(tmp_path: Path) -> None:
    with pytest.raises(repertoire.NotFound):
        repertoire.delete(tmp_path, "stephane", "black", if_match=None)
    written = repertoire.write(tmp_path, "stephane", "black", CHAPTER, if_match=None)
    with pytest.raises(repertoire.VersionRequired):
        repertoire.delete(tmp_path, "stephane", "black", if_match=None)
    repertoire.delete(tmp_path, "stephane", "black", if_match=written.version)
    with pytest.raises(repertoire.NotFound):
        repertoire.read(tmp_path, "stephane", "black")


def test_players_are_apart(tmp_path: Path) -> None:
    repertoire.write(tmp_path, "stephane", "black", CHAPTER, if_match=None)
    assert repertoire.overview(tmp_path, "leader") == {"white": None, "black": None}


@pytest.mark.parametrize("player_id", ["../leader", "a/b", "", "x" * 40])
def test_a_player_id_cannot_escape_the_directory(tmp_path: Path, player_id: str) -> None:
    with pytest.raises(repertoire.RepertoireError):
        repertoire.write(tmp_path, player_id, "black", CHAPTER, if_match=None)


def test_unknown_colour_is_refused(tmp_path: Path) -> None:
    with pytest.raises(repertoire.RepertoireError, match="white ou black"):
        repertoire.write(tmp_path, "stephane", "red", CHAPTER, if_match=None)


def test_files_are_private(tmp_path: Path) -> None:
    repertoire.write(tmp_path, "stephane", "black", CHAPTER, if_match=None)
    path = repertoire.path_of(tmp_path, "stephane", "black")
    assert stat.S_IMODE(path.stat().st_mode) == repertoire.FILE_MODE
    assert stat.S_IMODE(path.parent.stat().st_mode) == repertoire.DIR_MODE


def test_player_id_is_normalised(tmp_path: Path) -> None:
    repertoire.write(tmp_path, "Stephane", "black", CHAPTER, if_match=None)
    assert repertoire.read(tmp_path, "stephane", "black") == CHAPTER


# A Lichess study export : an introduction without moves, two lines sharing
# their start, and a chapter already contained in another.
STUDY = """[Event "Caro-Kann: Introduction"]
[Result "*"]

{ Bienvenue } *

[Event "Caro-Kann: Echange"]
[ECO "B13"]
[Opening "Caro-Kann Defense: Exchange Variation"]
[Result "*"]

1. e4 c6 2. d4 d5 3. exd5 { forcé } cxd5 4. Bd3 Nc6 *

[Event "Caro-Kann: Avance"]
[ECO "B12"]
[Opening "Caro-Kann Defense: Advance Variation"]
[Result "*"]

1. e4 c6 2. d4 d5 3. e5 Bf5 4. Nf3 ( 4. Nc3 e6 ) 4... e6 *

[Event "Caro-Kann: Echange court"]
[Result "*"]

1. e4 c6 2. d4 d5 3. exd5 { symétrie } cxd5 *
"""


def test_a_study_is_merged_into_one_tree(tmp_path: Path) -> None:
    summary = repertoire.write(tmp_path, "stephane", "black", STUDY, if_match=None)
    # The last chapter adds only a comment : not a duplicate (review #389).
    assert summary.imported == {
        "chapters": 4,
        "empty": 1,
        "duplicates": 0,
        "truncated": 0,
        "unattached": [],
    }
    assert (summary.lines, summary.positions) == (3, 14)
    stored = repertoire.read(tmp_path, "stephane", "black")
    game = repertoire.parse(stored)  # one standard game : opens anywhere
    assert game.headers["Event"] == "Répertoire (3 chapitres)"
    assert [v.move.uci() for v in game.next().next().next().next().variations] == ["e4d5", "e4e5"]
    # Each line is named where it ends, by its chapter's title, as a command
    # apart from the comment's text ; a comment met twice is kept once, two
    # different ones on the same move are both kept.
    assert "4. Bd3 Nc6 { [%chapter Caro-Kann: Echange] }" in stored
    assert "4... e6 { [%chapter Caro-Kann: Avance] }" in stored
    assert "{ forcé symétrie }" in stored
    assert "Bienvenue" not in stored


def test_a_merged_tree_written_again_is_the_same_version(tmp_path: Path) -> None:
    first = repertoire.write(tmp_path, "stephane", "black", STUDY, if_match=None)
    stored = repertoire.read(tmp_path, "stephane", "black")
    again = repertoire.write(tmp_path, "stephane", "black", stored, if_match=first.version)
    assert again.version == first.version
    assert again.imported == {
        "chapters": 1,
        "empty": 0,
        "duplicates": 0,
        "truncated": 0,
        "unattached": [],
    }


def test_nags_of_a_move_met_twice_are_kept(tmp_path: Path) -> None:
    text = "1. e4 c6 2. d4 d5 $1 *\n\n1. e4 c6 2. d4 d5 $14 3. e5 *\n"
    repertoire.write(tmp_path, "stephane", "black", text, if_match=None)
    stored = repertoire.read(tmp_path, "stephane", "black")
    assert "d5 $1 $14 3. e5" in stored


def test_a_single_game_is_stored_as_sent(tmp_path: Path) -> None:
    summary = repertoire.write(tmp_path, "stephane", "black", CHAPTER, if_match=None)
    assert summary.imported == {
        "chapters": 1,
        "empty": 0,
        "duplicates": 0,
        "truncated": 0,
        "unattached": [],
    }
    assert repertoire.overview(tmp_path, "stephane")["black"].keys() == {
        "color",
        "lines",
        "positions",
        "version",
        "updated",
    }  # « imported » belongs to the write only


@pytest.mark.parametrize(
    ("bad", "said"),
    [
        ('[Event "S: Panov"]\n\n1. e4 c6 2. c4 d5 3. Ke3 *', "illisible (chapitre 2 « S: Panov »)"),
        (
            '[Event "S: Zh"]\n[Variant "Crazyhouse"]\n\n1. e4 e5 *',
            "Variante non prise en charge (chapitre 2 « S: Zh »)",
        ),
        ("1. d4 d5 2. Ke3 *", "illisible (chapitre 2)"),
    ],
    ids=["coup-illegal", "variante", "sans-nom"],
)
def test_one_chapter_refused_refuses_the_study(tmp_path: Path, bad: str, said: str) -> None:
    text = "1. e4 c6 *\n\n" + bad + "\n"
    with pytest.raises(repertoire.RepertoireError) as refused:
        repertoire.write(tmp_path, "stephane", "black", text, if_match=None)
    assert said in str(refused.value)
    assert not (tmp_path / repertoire.DIRNAME).exists()


def test_chapters_all_without_moves_are_refused(tmp_path: Path) -> None:
    with pytest.raises(repertoire.RepertoireError, match="aucun coup"):
        repertoire.write(tmp_path, "stephane", "black", "{ a } *\n\n{ b } *\n", if_match=None)


def test_a_merged_tree_too_long_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    text = "1. e4 e5 *\n\n1. e4 c5 *\n"
    # The merged text carries a header the chapters had not : it is longer.
    monkeypatch.setattr(repertoire, "MAX_BYTES", len(text))
    with pytest.raises(repertoire.RepertoireError, match="Répertoire fusionné trop long"):
        repertoire.write(tmp_path, "stephane", "black", text, if_match=None)


def test_a_chapter_adding_only_a_comment_is_not_a_duplicate(tmp_path: Path) -> None:
    # Review #389 : it was counted a duplicate, and its name was not attached.
    text = (
        '[Event "S: Ligne"]\n\n1. e4 c6 *\n\n'
        '[Event "S: Note"]\n[ECO "B10"]\n\n1. e4 c6 { le plan } *\n\n'
        '[Event "S: Copie"]\n\n1. e4 c6 *\n'
    )
    summary = repertoire.write(tmp_path, "stephane", "black", text, if_match=None)
    assert summary.imported == {
        "chapters": 3,
        "empty": 0,
        "duplicates": 1,
        "truncated": 0,
        "unattached": [],
    }
    stored = repertoire.read(tmp_path, "stephane", "black")
    assert "c6 { [%chapter S: Ligne] le plan [%chapter S: Note] }" in stored


def test_a_comment_before_a_move_met_twice_is_kept(tmp_path: Path) -> None:
    # Review #389 : the starting comment of a move already there was lost.
    text = "1. e4 c6 2. d4 *\n\n1. e4 c6 ( { autre idée } 1... e5 ) ( { sinon } 1... c6 ) *\n"
    repertoire.write(tmp_path, "stephane", "black", text, if_match=None)
    assert "autre idée" in repertoire.read(tmp_path, "stephane", "black")


# -- built piece by piece (step 3d) -------------------------------------------

EXCHANGE = '[Event "Echange"]\n\n1. e4 c6 2. d4 d5 3. exd5 cxd5 4. Bd3 Nc6 *\n'
ADVANCE = '[Event "Avance"]\n[ECO "B12"]\n\n1. e4 c6 2. d4 d5 3. e5 Bf5 *\n'


def test_the_repertoire_is_built_file_after_file(tmp_path: Path) -> None:
    first = repertoire.merge(tmp_path, "stephane", "black", EXCHANGE, if_match=None)
    assert (first.lines, first.positions) == (1, 8)
    assert first.imported == {
        "chapters": 1,
        "empty": 0,
        "duplicates": 0,
        "truncated": 0,
        "unattached": [],
        "added": 8,
    }
    second = repertoire.merge(tmp_path, "stephane", "black", ADVANCE, if_match=first.version)
    assert (second.lines, second.positions) == (2, 10)
    assert second.imported == {
        "chapters": 1,
        "empty": 0,
        "duplicates": 0,
        "truncated": 0,
        "unattached": [],
        "added": 2,
    }
    stored = repertoire.read(tmp_path, "stephane", "black")
    assert stored.count("[Event ") == 1  # still one standard game
    assert "3. exd5 ( 3. e5 Bf5 { [%chapter Avance] } ) 3... cxd5 4. Bd3 Nc6" in stored
    assert '[Site "?"]' not in stored  # the empty headers of the reading are not written


def test_adding_to_a_single_game_stored_as_sent_keeps_it(tmp_path: Path) -> None:
    written = repertoire.write(tmp_path, "stephane", "black", CHAPTER, if_match=None)
    added = repertoire.merge(tmp_path, "stephane", "black", ADVANCE, if_match=written.version)
    assert added.lines == written.lines + 1
    stored = repertoire.read(tmp_path, "stephane", "black")
    assert "Caro-Kann, echange" in stored and "3. e5 Bf5" in stored


def test_adding_names_the_version_read(tmp_path: Path) -> None:
    first = repertoire.merge(tmp_path, "stephane", "black", EXCHANGE, if_match=None)
    with pytest.raises(repertoire.VersionRequired):
        repertoire.merge(tmp_path, "stephane", "black", ADVANCE, if_match=None)
    with pytest.raises(repertoire.StaleVersion):
        repertoire.merge(tmp_path, "stephane", "black", ADVANCE, if_match="0" * 16)
    assert repertoire.read(tmp_path, "stephane", "black").count("e5") == 0
    assert repertoire.overview(tmp_path, "stephane")["black"]["version"] == first.version


def test_adding_what_is_already_there_changes_nothing(tmp_path: Path) -> None:
    first = repertoire.merge(tmp_path, "stephane", "black", EXCHANGE, if_match=None)
    again = repertoire.merge(tmp_path, "stephane", "black", EXCHANGE, if_match=first.version)
    assert again.imported == {
        "chapters": 1,
        "empty": 0,
        "duplicates": 1,
        "truncated": 0,
        "unattached": [],
        "added": 0,
    }
    assert again.version == first.version


def test_a_refused_addition_leaves_the_repertoire_as_it_was(tmp_path: Path) -> None:
    first = repertoire.merge(tmp_path, "stephane", "black", EXCHANGE, if_match=None)
    before = repertoire.read(tmp_path, "stephane", "black")
    bad = ADVANCE + '\n[Event "S: Faux"]\n\n1. e4 c6 2. Ke3 *\n'
    with pytest.raises(repertoire.RepertoireError, match="chapitre 2"):
        repertoire.merge(tmp_path, "stephane", "black", bad, if_match=first.version)
    assert repertoire.read(tmp_path, "stephane", "black") == before


def test_an_addition_past_the_limit_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = repertoire.merge(tmp_path, "stephane", "black", EXCHANGE, if_match=None)
    stored = repertoire.read(tmp_path, "stephane", "black")
    monkeypatch.setattr(repertoire, "MAX_BYTES", len(stored.encode("utf-8")) + 5)
    with pytest.raises(repertoire.RepertoireError, match="fusionné trop long"):
        repertoire.merge(tmp_path, "stephane", "black", ADVANCE, if_match=first.version)
    assert repertoire.read(tmp_path, "stephane", "black") == stored


def test_adding_nothing_to_a_game_stored_as_sent_keeps_its_text(tmp_path: Path) -> None:
    # The game kept its own layout (a line break in the moves) : written again
    # by python-chess it would differ, and the version change for nothing.
    written = repertoire.write(tmp_path, "stephane", "black", CHAPTER, if_match=None)
    again = repertoire.merge(tmp_path, "stephane", "black", CHAPTER, if_match=written.version)
    assert again.imported["added"] == 0 and again.imported["duplicates"] == 1
    assert again.version == written.version
    assert repertoire.read(tmp_path, "stephane", "black") == CHAPTER


# -- the chapter's name, apart from the comment --------------------------------


@pytest.mark.parametrize(
    ("headers", "name"),
    [
        ('[Event "Étude: Avance"]\n[ECO "B12"]\n[Opening "Caro-Kann"]', "Étude: Avance"),
        ('[Event "?"]\n[ECO "B12"]\n[Opening "Caro-Kann"]', "B12 Caro-Kann"),
        ('[ECO "B12"]', "B12"),
        ("", ""),
    ],
    ids=["event", "eco-opening", "eco", "rien"],
)
def test_a_chapter_is_named_by_its_title_else_its_opening(headers: str, name: str) -> None:
    game = repertoire.parse(f"{headers}\n\n1. e4 c6 *\n")
    assert repertoire.label(game) == name


def test_a_chapter_s_name_cannot_break_the_comment() -> None:
    assert repertoire.chapter_mark("Étude: [Avance] {court}") == "[%chapter Étude: Avance court]"
    assert repertoire.chapter_mark(" [ ] ") == ""


# -- the comment before a chapter's first move (owner's decision, 28/12) --------

INTROS = """[Event "Avance"]

{ L'avance : les Blancs prennent l'espace. [%csl Ge5] } 1. e4 c6 2. d4 d5 3. e5 Bf5 *

[Event "Echange"]

{ L'échange : une structure symétrique. } 1. e4 c6 2. d4 d5 3. exd5 cxd5 *
"""


def test_a_chapter_s_introduction_is_kept_where_its_own_line_begins(tmp_path: Path) -> None:
    repertoire.write(tmp_path, "stephane", "black", INTROS, if_match=None)
    stored = repertoire.read(tmp_path, "stephane", "black")
    # The second chapter's line begins with 3.exd5 : its introduction goes before it.
    assert "( { L'échange : une structure symétrique. } 3. exd5" in stored
    # The first one's, on its first move ; its square of the start position goes.
    assert "{ L'avance : les Blancs prennent l'espace. } 1. e4" in stored
    assert "Ge5" not in stored


def test_an_introduction_met_twice_is_kept_once(tmp_path: Path) -> None:
    first = repertoire.write(tmp_path, "stephane", "black", INTROS, if_match=None)
    repertoire.merge(tmp_path, "stephane", "black", INTROS, if_match=first.version)
    assert repertoire.read(tmp_path, "stephane", "black").count("structure symétrique") == 1


def test_a_chapter_adding_only_its_introduction_is_not_a_duplicate(tmp_path: Path) -> None:
    text = (
        '[Event "S: Ligne"]\n\n1. e4 c6 *\n\n'
        '[Event "S: Note"]\n\n{ Le Caro-Kann, solide. } 1. e4 c6 *\n'
    )
    summary = repertoire.write(tmp_path, "stephane", "black", text, if_match=None)
    assert summary.imported["duplicates"] == 0
    # Nothing new on the main line : the introduction goes on its last move.
    assert "{ Le Caro-Kann, solide. } 1... c6" in repertoire.read(tmp_path, "stephane", "black")
