"""Handlers of the board annotations tools (#395, PR 2)."""

from __future__ import annotations

from pathlib import Path

from palamede_chessboard.board_annotations import (
    clear_annotations,
    get_annotations,
    set_annotations,
)


def _payload(annotations: dict[int, list[dict]]) -> dict:
    return {"status": "ok", "annotations": {str(p): s for p, s in sorted(annotations.items())}}


async def _handle_chess_set_board_annotations(arguments: dict, games_dir: Path) -> dict:
    return _payload(
        set_annotations(
            arguments["game_id"],
            ply=arguments["ply"],
            shapes=arguments["shapes"],
            games_dir=games_dir,
        )
    )


async def _handle_chess_clear_board_annotations(arguments: dict, games_dir: Path) -> dict:
    return _payload(
        clear_annotations(arguments["game_id"], ply=arguments.get("ply"), games_dir=games_dir)
    )


async def _handle_chess_get_board_annotations(arguments: dict, games_dir: Path) -> dict:
    return _payload(get_annotations(arguments["game_id"], games_dir=games_dir))
