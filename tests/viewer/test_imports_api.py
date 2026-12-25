"""Imported games over HTTP (#376, step 1) : owner = the token's player, private."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from palamede_chessboard import imports
from palamede_chessboard.players import registry
from tests.test_imports import LICHESS_PGN, RAW_PGN, SECRET

ALL = "/api/me/imports"
ONE = "/api/me/imports/import.lichess.AbCd1234"
POSITIONS = ONE + "/positions"


@pytest.fixture
def tokens(games_dir: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    monkeypatch.delenv(registry.REGISTRY_ENV, raising=False)
    issued = {}
    for pid, kind in (("stephane", "human"), ("leader", "agent")):
        registry.add_player(games_dir, pid, kind=kind)
        issued[pid] = registry.issue_token(games_dir, pid, label="tests")
    issued["recovery"] = registry.issue_token(
        games_dir, "stephane", label="tests", token_class="recovery"
    )
    return issued


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _import(client: TestClient, token: str, **body: str):
    return client.post(ALL, json=body, headers=_auth(token))


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("post", ALL),
        ("get", ALL),
        ("get", ONE),
        ("get", POSITIONS),
        ("get", ONE + "/drills"),
        ("delete", ONE),
    ],
)
def test_every_route_needs_an_account_token(
    client: TestClient, tokens: dict, method: str, path: str
) -> None:
    kwargs = {"json": {"pgn": RAW_PGN}} if method == "post" else {}
    assert client.request(method, path, **kwargs).status_code == 401
    refused = client.request(method, path, headers=_auth(tokens["recovery"]), **kwargs)
    assert refused.status_code == 401


def test_import_a_pgn_then_export_it(client: TestClient, tokens: dict) -> None:
    r = _import(client, tokens["stephane"], pgn=LICHESS_PGN)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["player"] == "stephane"
    assert body["game_id"] == "import.lichess.AbCd1234"
    assert body["stripped_headers"] == ["LichessToken"]
    assert SECRET not in r.text
    got = client.get(ONE, headers=_auth(tokens["stephane"]))
    assert got.status_code == 200
    assert got.headers["content-type"].startswith("application/x-chess-pgn")
    assert SECRET not in got.text and "Qxf7#" in got.text
    listed = client.get(ALL, headers=_auth(tokens["stephane"])).json()
    assert [g["game_id"] for g in listed["games"]] == [body["game_id"]]


def test_an_import_is_private(client: TestClient, tokens: dict) -> None:
    assert _import(client, tokens["stephane"], pgn=LICHESS_PGN).status_code == 201
    other = _auth(tokens["leader"])
    assert client.get(ONE, headers=other).status_code == 404
    assert client.get(POSITIONS, headers=other).status_code == 404
    assert client.delete(ONE, headers=other).status_code == 404
    assert client.get(ALL, headers=other).json() == {"player": "leader", "games": []}
    # never in the general listing, nor where a game of the server is read
    listing = client.get("/api/games", headers=_auth(tokens["stephane"])).json()
    assert "import.lichess.AbCd1234" not in str(listing)
    for route in ("/api/raw", "/api/positions", "/api/board.svg"):
        r = client.get(route, params={"game_id": "import.lichess.AbCd1234"})
        assert r.status_code == 404, route
        assert r.json()["detail"] == client.get(route, params={"game_id": "nope"}).json()[
            "detail"
        ].replace("nope", "import.lichess.AbCd1234")  # the very answer of an unknown game


def test_delete(client: TestClient, tokens: dict) -> None:
    _import(client, tokens["stephane"], pgn=LICHESS_PGN)
    r = client.delete(ONE, headers=_auth(tokens["stephane"]))
    assert r.json() == {"player": "stephane", "game_id": "import.lichess.AbCd1234", "deleted": True}
    assert client.get(ONE, headers=_auth(tokens["stephane"])).status_code == 404


@pytest.mark.parametrize(
    ("body", "status"),
    [
        ({}, 422),
        ({"pgn": RAW_PGN, "url": "https://lichess.org/AbCd1234"}, 422),
        ({"pgn": RAW_PGN, "owner": "leader"}, 422),
        ({"pgn": '[Result "*"]\n\n1. e4 *'}, 422),
        ({"pgn": "1. e4 {" + "x" * imports.MAX_BYTES + "} 1-0"}, 413),
        ({"url": "https://evil.example/AbCd1234"}, 422),
    ],
    ids=["vide", "les-deux", "champ-inconnu", "en-cours", "trop-long", "hors-lichess"],
)
def test_refusals(client: TestClient, tokens: dict, body: dict, status: int) -> None:
    r = client.post(ALL, json=body, headers=_auth(tokens["stephane"]))
    assert r.status_code == status, r.text
    assert client.get(ALL, headers=_auth(tokens["stephane"])).json()["games"] == []


def test_twice_is_a_409(client: TestClient, tokens: dict) -> None:
    assert _import(client, tokens["stephane"], pgn=RAW_PGN).status_code == 201
    assert _import(client, tokens["stephane"], pgn=RAW_PGN).status_code == 409


def test_a_lichess_link(client: TestClient, tokens: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(imports, "fetch_lichess", lambda lichess_id: LICHESS_PGN)
    r = _import(client, tokens["stephane"], url="https://lichess.org/AbCd1234")
    assert r.status_code == 201, r.text
    assert r.json()["stripped_headers"] == ["LichessToken"]


def test_lichess_down_is_a_502(
    client: TestClient, tokens: dict, monkeypatch: pytest.MonkeyPatch
) -> None:
    def down(lichess_id: str) -> str:
        raise imports.LichessUnavailable("Lichess ne répond pas : réessayez plus tard")

    monkeypatch.setattr(imports, "fetch_lichess", down)
    r = _import(client, tokens["stephane"], url="https://lichess.org/AbCd1234")
    assert r.status_code == 502
    assert r.json()["detail"] == "Lichess ne répond pas : réessayez plus tard"


def test_an_import_replays_in_the_viewer(client: TestClient, tokens: dict) -> None:
    # #376 step 2 : the shape of /api/positions, for the board of the viewer.
    _import(client, tokens["stephane"], pgn=LICHESS_PGN)
    r = client.get(POSITIONS, headers=_auth(tokens["stephane"]))
    assert r.status_code == 200, r.text
    assert r.headers["cache-control"] == "no-store"
    body = r.json()
    assert body["result"] == "1-0"
    assert body["positions"][0] == {
        "fen": "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
        "san": None,
        "from": None,
        "to": None,
        "color": None,
        "shapes": [],  # no arrow nor square in this PGN's comments (#395)
    }
    assert [p["san"] for p in body["positions"][1:]][-1] == "Qxf7#"
    assert body["positions"][-1]["from"] == "h5" and body["positions"][-1]["to"] == "f7"
    assert body["headers"]["White"] and "LichessToken" not in body["headers"]
    assert SECRET not in r.text


@pytest.mark.parametrize("game_id", ["import.nope", ".import.lichess.AbCd1234"])
def test_replaying_an_unknown_import_is_a_404(
    client: TestClient, tokens: dict, game_id: str
) -> None:
    _import(client, tokens["stephane"], pgn=LICHESS_PGN)
    r = client.get(f"{ALL}/{game_id}/positions", headers=_auth(tokens["stephane"]))
    assert r.status_code == 404
    assert r.json()["detail"] == "Partie importée introuvable"


DRILL = ONE + "/drill"
STEP = {"side": "white", "start": 0, "end": 7, "ply": 0}


def test_training_needs_an_account_token(client: TestClient, tokens: dict) -> None:
    assert client.post(DRILL, json=STEP).status_code == 401
    assert client.post(DRILL, json=STEP, headers=_auth(tokens["recovery"])).status_code == 401


def test_training_on_a_passage(client: TestClient, tokens: dict) -> None:
    # #376 step 3 : the server judges the move and plays the opponent's.
    _import(client, tokens["stephane"], pgn=LICHESS_PGN)
    me = _auth(tokens["stephane"])
    wrong = client.post(DRILL, json={**STEP, "uci": "d2d4"}, headers=me)
    assert wrong.status_code == 200, wrong.text
    assert wrong.headers["cache-control"] == "no-store"
    assert wrong.json()["correct"] is False and wrong.json()["expected"]["san"] == "e4"
    right = client.post(DRILL, json={**STEP, "uci": "e2e4"}, headers=me).json()
    assert right["correct"] is True and right["reply"]["san"] == "e5" and right["ply"] == 2


def test_training_on_someone_else_s_import_is_a_404(client: TestClient, tokens: dict) -> None:
    _import(client, tokens["stephane"], pgn=LICHESS_PGN)
    r = client.post(DRILL, json=STEP, headers=_auth(tokens["leader"]))
    assert r.status_code == 404
    assert r.json()["detail"] == "Partie importée introuvable"


@pytest.mark.parametrize(
    ("body", "detail"),
    [
        ({**STEP, "side": "red"}, "Camp inconnu : white ou black"),
        ({**STEP, "end": 99}, "Passage invalide : début avant la fin, entre 0 et 7 demi-coups"),
        ({**STEP, "ply": 1, "uci": "e7e5"}, "Ce n'est pas à vous de jouer à ce coup du passage"),
    ],
    ids=["camp", "passage", "pas-son-tour"],
)
def test_training_refusals_are_said_in_french(
    client: TestClient, tokens: dict, body: dict, detail: str
) -> None:
    _import(client, tokens["stephane"], pgn=LICHESS_PGN)
    r = client.post(DRILL, json=body, headers=_auth(tokens["stephane"]))
    assert r.status_code == 422 and r.json()["detail"] == detail


def test_training_takes_no_other_field(client: TestClient, tokens: dict) -> None:
    _import(client, tokens["stephane"], pgn=LICHESS_PGN)
    r = client.post(DRILL, json={**STEP, "player": "leader"}, headers=_auth(tokens["stephane"]))
    assert r.status_code == 422


# ---- mastery (#376, step 3, PR 2) --------------------------------------------

DRILLS = ONE + "/drills"
# LICHESS_PGN : 1. e4 e5 2. Bc4 Nc6 3. Qh5 Nf6 4. Qxf7#, White's moves to find.
WHITE_MOVES = (("e2e4", 0), ("f1c4", 2), ("d1h5", 4), ("h5f7", 6))


def _play_passage(client: TestClient, me: dict, *, wrong_at: int | None = None) -> dict:
    """The whole passage as White ; one wrong move first at ``wrong_at`` if given."""
    assert client.post(DRILL, json=STEP, headers=me).json()["done"] is False
    last: dict = {}
    for uci, ply in WHITE_MOVES:
        if ply == wrong_at:
            assert (
                client.post(DRILL, json={**STEP, "ply": ply, "uci": "a2a3"}, headers=me).json()[
                    "correct"
                ]
                is False
            )
        last = client.post(DRILL, json={**STEP, "ply": ply, "uci": uci}, headers=me).json()
        assert "progress" in last if ply == 6 else "progress" not in last
    return last


def test_the_end_of_a_passage_says_its_progress(client: TestClient, tokens: dict) -> None:
    _import(client, tokens["stephane"], pgn=LICHESS_PGN)
    me = _auth(tokens["stephane"])
    end = _play_passage(client, me)
    assert end["done"] is True
    progress = end["progress"]
    assert progress["outcome"] == "counted" and progress["streak"] == 1
    assert progress["mastered"] is False and progress["needed"] == 3
    # The same day : counted once.
    assert _play_passage(client, me)["progress"]["outcome"] == "same_day"


def test_a_wrong_move_resets_the_series(client: TestClient, tokens: dict) -> None:
    _import(client, tokens["stephane"], pgn=LICHESS_PGN)
    me = _auth(tokens["stephane"])
    _play_passage(client, me)
    progress = _play_passage(client, me, wrong_at=4)["progress"]
    assert progress["outcome"] == "reset" and progress["streak"] == 0
    assert progress["attempts"] == 2 and progress["successes"] == 1


def test_the_passages_trained_are_listed(client: TestClient, tokens: dict) -> None:
    _import(client, tokens["stephane"], pgn=LICHESS_PGN)
    me = _auth(tokens["stephane"])
    empty = client.get(DRILLS, headers=me)
    assert empty.status_code == 200 and empty.headers["cache-control"] == "no-store"
    assert empty.json() == {"game_id": "import.lichess.AbCd1234", "passages": []}
    _play_passage(client, me)
    [passage] = client.get(DRILLS, headers=me).json()["passages"]
    assert (passage["side"], passage["start"], passage["end"]) == ("white", 0, 7)
    assert passage["streak"] == 1 and "attempt" not in passage and "outcome" not in passage


def test_someone_else_s_passages_are_a_404(client: TestClient, tokens: dict) -> None:
    _import(client, tokens["stephane"], pgn=LICHESS_PGN)
    _play_passage(client, _auth(tokens["stephane"]))
    r = client.get(DRILLS, headers=_auth(tokens["leader"]))
    assert r.status_code == 404 and r.json()["detail"] == "Partie importée introuvable"
    # Leader's own import of the same game starts from nothing.
    _import(client, tokens["leader"], pgn=LICHESS_PGN)
    assert client.get(DRILLS, headers=_auth(tokens["leader"])).json()["passages"] == []


def test_deleting_the_import_forgets_its_passages(client: TestClient, tokens: dict) -> None:
    _import(client, tokens["stephane"], pgn=LICHESS_PGN)
    me = _auth(tokens["stephane"])
    _play_passage(client, me)
    assert client.delete(ONE, headers=me).status_code == 200
    assert client.get(DRILLS, headers=me).status_code == 404
    _import(client, tokens["stephane"], pgn=LICHESS_PGN)
    assert client.get(DRILLS, headers=me).json()["passages"] == []


STUDY_PGN = """[Event "Caro-Kann: Avance"]
[Site "https://lichess.org/AbCd1234"]
[White "Blanc"]
[Black "Noir"]
[Result "1-0"]

{ [%csl Ge4] Le centre. } 1. e4 c6 2. d4 d5 3. e5 { [%cal Gc8f5,Ye7e6] Le fou sort avant e6. }
3... Bf5 ( 3... c5 { [%cal Rd4c5] } ) 4. Nf3 e6 1-0
"""


def test_an_import_s_arrows_and_squares_come_with_its_positions(
    client: TestClient, tokens: dict
) -> None:
    # #395 : the [%cal] / [%csl] tags of the PGN's comments, per ply, for chessground.
    assert _import(client, tokens["stephane"], pgn=STUDY_PGN).status_code == 201
    positions = client.get(POSITIONS, headers=_auth(tokens["stephane"])).json()["positions"]
    assert positions[0]["shapes"] == [{"orig": "e4", "brush": "green"}]  # before the 1st move
    assert positions[5]["san"] == "e5"
    assert positions[5]["shapes"] == [
        {"orig": "c8", "dest": "f5", "brush": "green"},
        {"orig": "e7", "dest": "e6", "brush": "yellow"},
    ]
    assert positions[6]["shapes"] == []  # 3...Bf5 : nothing, the variation's arrow stays apart
    assert all("shapes" in p for p in positions)
