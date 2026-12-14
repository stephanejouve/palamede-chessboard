"""Games imported from elsewhere (#376, step 1) : validation, privacy, Lichess fetch."""

from __future__ import annotations

import io
import logging
import stat
import urllib.error
from pathlib import Path

import pytest

from palamede_chessboard import imports
from palamede_chessboard.chess_elo.pgn_scan import collect_rated_games
from palamede_chessboard.chessboard_state import GameNotFoundError, GameState, list_games

#: Synthetic : the headers of a Chessnut export of a Lichess game, a fake token.
SECRET = "SECRET-VALUE-376"
LICHESS_PGN = f"""[Event "Casual blitz game"]
[Site "https://lichess.org/AbCd1234"]
[Date "2026.12.12"]
[White "Blanc"]
[Black "Noir"]
[Result "1-0"]
[TimeControl "300+0"]
[Rated "true"]
[LichessToken "{SECRET}"]
[ChessnutGameId "42"]
[PlayerSide "white"]

1. e4 {{ [%clk 0:05:00] }} 1... e5 {{ [%clk 0:05:00] }} 2. Bc4 Nc6 3. Qh5 Nf6 4. Qxf7# 1-0
"""
RAW_PGN = """[White "A"]
[Black "B"]
[Result "0-1"]

1. f3 e5 2. g4 Qh4# 0-1
"""


def test_lichess_pgn_is_stored_privately_without_its_token(tmp_path: Path) -> None:
    summary, stripped = imports.store(tmp_path, "stephane", LICHESS_PGN)
    assert summary.game_id == "import.lichess.AbCd1234"
    assert stripped == ["LichessToken"]
    assert (summary.white, summary.black, summary.result, summary.plies) == (
        "Blanc",
        "Noir",
        "1-0",
        7,
    )
    path = tmp_path / "imports" / "stephane" / "import.lichess.AbCd1234.pgn"
    text = path.read_text(encoding="utf-8")
    assert SECRET not in text and "LichessToken" not in text
    assert '[Mode "import"]' in text and "[Rated" not in text
    assert "[%clk 0:05:00]" in text and '[PlayerSide "white"]' in text
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700


def test_the_token_never_reaches_the_log(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    imports.store(tmp_path, "stephane", LICHESS_PGN)
    with pytest.raises(imports.AlreadyImported):
        imports.store(tmp_path, "stephane", LICHESS_PGN)
    assert SECRET not in caplog.text
    assert "LichessToken" in caplog.text  # the name is logged, never the value


def test_an_import_loads_as_a_finished_game_out_of_the_elo(tmp_path: Path) -> None:
    summary, _ = imports.store(tmp_path, "stephane", LICHESS_PGN)
    state = GameState.load(summary.game_id, games_dir=imports.player_dir(tmp_path, "stephane"))
    assert state.metadata.result == "1-0"
    assert state.metadata.rated is False
    assert state.metadata.mode == "import"
    assert state.board.is_checkmate()


def test_an_import_is_invisible_to_whatever_reads_the_games_dir(tmp_path: Path) -> None:
    summary, _ = imports.store(tmp_path, "stephane", LICHESS_PGN)
    assert list_games(games_dir=tmp_path) == []
    assert collect_rated_games(tmp_path) == []
    with pytest.raises(GameNotFoundError):
        GameState.load(summary.game_id, games_dir=tmp_path)


def test_imports_are_per_player(tmp_path: Path) -> None:
    summary, _ = imports.store(tmp_path, "stephane", LICHESS_PGN)
    imports.store(tmp_path, "leader", LICHESS_PGN)  # the same game, another owner
    with pytest.raises(imports.NotFound):
        imports.read(tmp_path, "junior", summary.game_id)
    assert imports.listing(tmp_path, "junior") == []
    assert [g["game_id"] for g in imports.listing(tmp_path, "leader")] == [summary.game_id]


@pytest.mark.parametrize(
    ("site", "game_id_header", "expected"),
    [
        ("https://lichess.org/game/AbCd1234", 'GameId "AbCd1234"', "import.lichess.AbCd1234"),
        ("https://lichess.org/AbCd1234", 'Annotator "x"', "import.lichess.AbCd1234"),
        ("https://lichess.org", 'GameId "AbCd1234"', "import.lichess.AbCd1234"),
        ("?", 'LichessGameId "AbCd1234"', "import.lichess.AbCd1234"),
        ("https://other.example/AbCd1234", 'GameId "AbCd1234"', None),
    ],
    ids=["export-lichess", "lien-joueur", "gameid", "chessnut", "autre-site"],
)
def test_a_pasted_pgn_is_recognised_as_lichess_by_its_headers(
    tmp_path: Path, site: str, game_id_header: str, expected: str | None
) -> None:
    pgn = RAW_PGN.replace("[Result", f'[Site "{site}"]\n[{game_id_header}]\n[Result')
    summary, _ = imports.store(tmp_path, "stephane", pgn)
    if expected is None:
        assert not summary.game_id.startswith(imports.LICHESS_PREFIX)
    else:
        assert summary.game_id == expected


def test_a_link_names_the_game_whatever_its_headers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _lichess_answers(monkeypatch, RAW_PGN.encode())  # no Site, no GameId
    summary, _ = imports.store_lichess(tmp_path, "stephane", "https://lichess.org/AbCd1234")
    assert summary.game_id == "import.lichess.AbCd1234"


def test_raw_pgn_gets_a_digest_id_and_a_second_import_is_refused(tmp_path: Path) -> None:
    summary, stripped = imports.store(tmp_path, "stephane", RAW_PGN)
    assert summary.game_id.startswith("import.") and len(summary.game_id) == len("import.") + 16
    assert stripped == []
    renamed = RAW_PGN.replace('[White "A"]', '[White "Autre nom"]')
    with pytest.raises(imports.AlreadyImported):
        imports.store(tmp_path, "stephane", renamed)  # same moves, same game


@pytest.mark.parametrize(
    "name", ["LichessToken", "API_SECRET", "Password", "OAuthCode", "authorization"]
)
def test_every_sensitive_header_is_stripped(tmp_path: Path, name: str) -> None:
    pgn = RAW_PGN.replace("[Result", f'[{name} "{SECRET}"]\n[Result')
    _, stripped = imports.store(tmp_path, "stephane", pgn)
    assert stripped == [name]
    (only,) = (tmp_path / "imports" / "stephane").glob("*.pgn")
    assert SECRET not in only.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("text", "error", "said"),
    [
        ("", imports.ImportRefused, "Aucune partie"),
        ('[Result "1-0"]\n\n1. e4 e5 2. Ke3 1-0', imports.ImportRefused, "illisible"),
        (RAW_PGN + "\n" + RAW_PGN, imports.ImportRefused, "plusieurs"),
        ('[Result "1-0"]\n\n1-0', imports.ImportRefused, "aucun coup"),
        ('[Result "*"]\n\n1. e4 e5 *', imports.ImportRefused, "pas terminée"),
        (RAW_PGN.replace('"A"', '"A}B"'), imports.ImportRefused, "caractère interdit"),
        ("1. e4 {" + "x" * imports.MAX_BYTES + "} 1-0", imports.TooLarge, "trop long"),
    ],
    ids=["vide", "coup-illegal", "deux-parties", "sans-coup", "en-cours", "accolade", "trop-long"],
)
def test_invalid_pgn_is_refused_and_nothing_written(
    tmp_path: Path, text: str, error: type, said: str
) -> None:
    with pytest.raises(error, match=said):
        imports.store(tmp_path, "stephane", text)
    assert not (tmp_path / "imports").exists()


def test_refusal_of_a_bad_header_never_quotes_a_stripped_value(tmp_path: Path) -> None:
    pgn = RAW_PGN.replace("[Result", f'[LichessToken "{SECRET}}}"]\n[Result')
    summary, stripped = imports.store(tmp_path, "stephane", pgn)  # stripped before the check
    assert stripped == ["LichessToken"] and summary.result == "0-1"


@pytest.mark.parametrize(
    "game_id", ["../leader/import.lichess.AbCd1234", "../../imports/leader/import.lichess.AbCd1234"]
)
def test_another_players_import_is_out_of_reach(tmp_path: Path, game_id: str) -> None:
    imports.store(tmp_path, "leader", LICHESS_PGN)
    imports.store(tmp_path, "stephane", RAW_PGN)  # the directory exists
    with pytest.raises(imports.NotFound):
        imports.read(tmp_path, "stephane", game_id)
    with pytest.raises(imports.NotFound):
        imports.delete(tmp_path, "stephane", game_id)
    assert imports.read(tmp_path, "leader", "import.lichess.AbCd1234")


def test_delete(tmp_path: Path) -> None:
    summary, _ = imports.store(tmp_path, "stephane", RAW_PGN)
    imports.delete(tmp_path, "stephane", summary.game_id)
    assert imports.listing(tmp_path, "stephane") == []
    with pytest.raises(imports.NotFound):
        imports.delete(tmp_path, "stephane", summary.game_id)


# ---- Lichess links -----------------------------------------------------------


@pytest.mark.parametrize(
    "link",
    [
        "https://lichess.org/AbCd1234",
        "https://lichess.org/AbCd1234wxyz",
        "https://lichess.org/AbCd1234/black",
        "https://lichess.org/AbCd1234#23",
        "http://www.lichess.org/AbCd1234",
        "  AbCd1234  ",
        "https://lichess.org/game/AbCd1234",
    ],
)
def test_lichess_links(link: str) -> None:
    assert imports.lichess_id_of(link) == "AbCd1234"


@pytest.mark.parametrize(
    "link",
    [
        "https://lichess.org.evil.example/AbCd1234",
        "https://evil.example/lichess.org/AbCd1234",
        "https://lichess.org/study/AbCd1234",
        "https://lichess.org/AbCd123",
        "file:///etc/passwd",
        "https://lichess.org@evil.example/AbCd1234",
    ],
)
def test_anything_else_is_refused_before_any_request(link: str) -> None:
    with pytest.raises(imports.ImportRefused, match="Lien non reconnu"):
        imports.lichess_id_of(link)


class _Answer(io.BytesIO):
    def __enter__(self) -> _Answer:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def _lichess_answers(monkeypatch: pytest.MonkeyPatch, answer: object) -> list[str]:
    asked: list[str] = []

    def fake_open(request, timeout):
        asked.append(request.full_url)
        assert timeout == imports.FETCH_TIMEOUT
        if isinstance(answer, BaseException):
            raise answer
        return _Answer(answer)

    monkeypatch.setattr(imports._OPENER, "open", fake_open)
    return asked


def test_a_link_fetches_the_export_the_server_builds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked = _lichess_answers(monkeypatch, LICHESS_PGN.encode())
    summary, stripped = imports.store_lichess(
        tmp_path, "stephane", "https://lichess.org/AbCd1234wxyz/white#7"
    )
    assert asked == [
        "https://lichess.org/game/export/AbCd1234?clocks=true&evals=false&opening=true"
    ]
    assert (summary.game_id, stripped) == ("import.lichess.AbCd1234", ["LichessToken"])
    with pytest.raises(imports.AlreadyImported):
        imports.store_lichess(tmp_path, "stephane", "https://lichess.org/AbCd1234")
    assert len(asked) == 1  # already there : Lichess is not asked again


def _http_error(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError("https://lichess.org/", code, "x", None, None)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("answer", "error", "said"),
    [
        (_http_error(404), imports.ImportRefused, "introuvable"),
        (_http_error(429), imports.LichessUnavailable, "réessayez"),
        (_http_error(302), imports.LichessUnavailable, "réessayez"),
        (urllib.error.URLError("down"), imports.LichessUnavailable, "ne répond pas"),
        (TimeoutError(), imports.LichessUnavailable, "ne répond pas"),
        (b"1. e4 {" + b"x" * imports.MAX_BYTES + b"} 1-0", imports.TooLarge, "trop long"),
        (b'[Result "*"]\n\n1. e4 *', imports.ImportRefused, "pas terminée"),
    ],
    ids=["404", "429", "redirect", "down", "timeout", "too-large", "in-progress"],
)
def test_lichess_failures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, answer: object, error: type, said: str
) -> None:
    _lichess_answers(monkeypatch, answer)
    with pytest.raises(error, match=said):
        imports.store_lichess(tmp_path, "stephane", "https://lichess.org/AbCd1234")
    assert not (tmp_path / "imports" / "stephane" / "import.lichess.AbCd1234.pgn").exists()


def test_redirects_are_not_followed() -> None:
    handler = imports._NoRedirect()
    assert handler.redirect_request(None, None, 302, "Found", {}, "http://evil.example/") is None


class _Endless(_Answer):
    """A body that never ends : only a bounded read comes back."""

    def read(self, size: int | None = -1) -> bytes:
        if size is None or size < 0:
            raise AssertionError("unbounded read of a Lichess answer")
        return b"x" * size


def test_an_endless_answer_is_read_up_to_the_cap_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(imports._OPENER, "open", lambda request, timeout: _Endless())
    with pytest.raises(imports.TooLarge):
        imports.store_lichess(tmp_path, "stephane", "https://lichess.org/AbCd1234")
