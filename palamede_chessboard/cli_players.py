"""CLI for the player registry (#34) : ``palamede-players``.

Usage ::

    palamede-players add leader --kind agent --name Leader
    palamede-players list
    palamede-players show leader
    palamede-players token leader --label "Claude Code Hera" --out /path/leader.token
    palamede-players revoke leader a1b2c3d4
    palamede-players disable tester
    palamede-players enable tester
    palamede-players delete tester --dry-run
    palamede-players admin owner
    palamede-players admin owner --remove
    palamede-players relay-teams chessnut-stephane-008g --black leader,admin,junior,cd --dry-run

The games directory comes from ``MCP_CHESSBOARD_GAMES_DIR`` (or
``--games-dir``). A new token is **never** printed by default : it is
written to ``--out`` (created ``0600``, an existing file is refused),
or to stdout only with an explicit ``--stdout``. It cannot be shown
again afterwards — only its id, label and dates.

``disable`` revokes every token of the account and keeps its name ;
``enable`` undoes it, a new token being issued apart. ``delete`` removes
an account that no game names, and frees its name (#362). ``admin``
makes a ``human`` account an administrator of the viewer's page, the only
way to : no route sets it.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from palamede_chessboard.errors import ChessboardError
from palamede_chessboard.paths import resolve_games_dir
from palamede_chessboard.player_prefs import PlayerPrefsError
from palamede_chessboard.players import registry
from palamede_chessboard.players.accounts import delete_account
from palamede_chessboard.players.relay_backfill import backfill_teams


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="palamede-players", description=__doc__.splitlines()[0])
    parser.add_argument("--games-dir", type=Path, default=None)
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="create a player")
    add.add_argument("player")
    add.add_argument("--kind", choices=registry.KINDS, required=True)
    add.add_argument("--name", default="", help="display name (default : the id)")

    sub.add_parser("list", help="list players (no token digests)")

    show = sub.add_parser("show", help="one player and its token ids")
    show.add_argument("player")

    tok = sub.add_parser("token", help="issue a new API token")
    tok.add_argument("player")
    tok.add_argument("--label", required=True, help="where the token is used")
    where = tok.add_mutually_exclusive_group(required=True)
    where.add_argument("--out", type=Path, help="file to create (0600, must not exist)")
    where.add_argument("--stdout", action="store_true", help="print the token (explicit)")

    rev = sub.add_parser("revoke", help="revoke a token by its id")
    rev.add_argument("player")
    rev.add_argument("token_id")

    for name, text in (
        ("disable", "revoke every token of an account, keep its name"),
        ("enable", "undo disable (issue a new token apart)"),
    ):
        sub.add_parser(name, help=text).add_argument("player")
    delete = sub.add_parser("delete", help="delete an account no game names, free its name")
    delete.add_argument("player")
    delete.add_argument("--dry-run", action="store_true", help="check only, write nothing")
    admin = sub.add_parser("admin", help="make a human account an administrator of the page")
    admin.add_argument("player")
    admin.add_argument("--remove", action="store_true", help="take the administration back")

    relay = sub.add_parser(
        "relay-teams", help="arbiter : add the teams of a relay game created before #281, once"
    )
    relay.add_argument("game_id")
    relay.add_argument("--white", default="", help="white members, comma separated")
    relay.add_argument("--black", default="", help="black members, comma separated")
    relay.add_argument("--dry-run", action="store_true", help="check only, write nothing")
    return parser


def _members(raw: str) -> list[str]:
    return [m.strip() for m in raw.split(",") if m.strip()]


def _issue_to_file(games_dir: Path, args: argparse.Namespace) -> None:
    """Create ``--out`` first (``O_EXCL``, ``0600``), then issue the token.

    Review Junior #54 : issuing first left an active token nobody held
    when the file could not be created (missing directory, existing
    file). If the issue itself fails, the empty file is removed.
    """
    fd = os.open(args.out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(registry.issue_token(games_dir, args.player, label=args.label) + "\n")
    except BaseException:
        args.out.unlink(missing_ok=True)
        raise


def _run(args: argparse.Namespace, games_dir: Path) -> None:
    if args.command == "add":
        print(
            json.dumps(
                registry.add_player(games_dir, args.player, kind=args.kind, display_name=args.name)
            )
        )
    elif args.command == "list":
        for p in registry.list_players(games_dir):
            active = sum(1 for t in p["tokens"] if t["revoked"] is None)
            state = "désactivé" if p["disabled"] else f"{active} jeton(s) actif(s)"
            print(f"{p['player_id']:<20} {p['kind']:<6} {state}  {p['display_name']}")
    elif args.command == "show":
        players = {p["player_id"]: p for p in registry.list_players(games_dir)}
        player_id = registry.player_id_of(args.player)
        if player_id not in players:
            raise registry.RegistryError(f"unknown player {player_id!r}")
        print(json.dumps(players[player_id], indent=2, ensure_ascii=False))
    elif args.command == "token":
        if args.stdout:
            print(registry.issue_token(games_dir, args.player, label=args.label))
        else:
            _issue_to_file(games_dir, args)
            print(f"jeton écrit dans {args.out} (0600)", file=sys.stderr)
    elif args.command == "revoke":
        registry.revoke_token(games_dir, args.player, args.token_id)
        print(f"jeton {args.token_id} révoqué", file=sys.stderr)
    elif args.command == "disable":
        revoked = registry.disable_player(games_dir, args.player)
        print(f"compte désactivé, {revoked} jeton(s) révoqué(s)", file=sys.stderr)
    elif args.command == "enable":
        registry.enable_player(games_dir, args.player)
        print("compte réactivé : émettre un nouveau jeton avec token", file=sys.stderr)
    elif args.command == "delete":
        player_id = delete_account(games_dir, args.player, dry_run=args.dry_run)
        outcome = "supprimable (rien écrit)" if args.dry_run else "supprimé, nom libéré"
        print(f"compte {player_id} {outcome}", file=sys.stderr)
    elif args.command == "admin":
        registry.set_admin(games_dir, args.player, admin=not args.remove)
        print("administration retirée" if args.remove else "administrateur", file=sys.stderr)
    elif args.command == "relay-teams":
        done = backfill_teams(
            games_dir,
            args.game_id,
            _members(args.white),
            _members(args.black),
            dry_run=args.dry_run,
        )
        print(json.dumps(done, ensure_ascii=False))


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    games_dir = args.games_dir or resolve_games_dir()
    try:
        _run(args, games_dir)
    except (registry.RegistryError, ChessboardError, PlayerPrefsError, OSError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
