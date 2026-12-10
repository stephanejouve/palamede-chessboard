"""Per-player repertoire storage (#373, step 1) : validation, versions, files."""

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
        ("1. e4 *\n\n1. d4 *\n", "plusieurs parties"),
        ('[FEN "8/8/8/8/8/8/8/K6k w - - 0 1"]\n[SetUp "1"]\n\n1. Kb1 *', "position initiale"),
        ('[Event "vide"]\n\n*', "aucun coup"),
        ("1. e4 " + "{" + "x" * repertoire.MAX_BYTES + "} *", "trop long"),
    ],
    ids=["vide", "coup-illegal", "deux-parties", "fen", "sans-coup", "trop-long"],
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
