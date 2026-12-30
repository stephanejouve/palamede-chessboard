"""Règles de découpage du dépôt (#5, #46), vérifiées en CI.

Module ≤ 500 lignes, fonction ≤ 80 lignes (fonction entière, décorateurs
et docstring compris). Jusqu'ici ces seuils n'étaient vérifiés qu'en
revue : #40 a fait passer ``_mcp_tool_schemas.py`` à 512 lignes sans que
rien ne le signale.
"""

from __future__ import annotations

import ast
from pathlib import Path

import palamede_chessnut

import palamede_chessboard
from palamede_chessboard._mcp_tool_schemas import TOOL_SCHEMAS

PACKAGE = Path(palamede_chessboard.__file__).parent
#: The Chessnut bridge lives in its own package (``chessnut/``), same rules.
PACKAGES = (PACKAGE, Path(palamede_chessnut.__file__).parent)
MODULE_MAX_LINES = 500
FUNCTION_MAX_LINES = 80


def _modules() -> list[Path]:
    return sorted(p for package in PACKAGES for p in package.rglob("*.py"))


def _name(path: Path) -> str:
    return str(path.relative_to(PACKAGE.parent))


def test_modules_stay_under_budget() -> None:
    over = {
        _name(p): n
        for p in _modules()
        if (n := len(p.read_text(encoding="utf-8").splitlines())) > MODULE_MAX_LINES
    }
    assert over == {}


def test_templates_stay_under_budget() -> None:
    """Same 500-line budget for the viewer templates (#46 : 861 → includes)."""
    over = {
        str(p.relative_to(PACKAGE)): n
        for p in sorted((PACKAGE / "templates").rglob("*.jinja"))
        if (n := len(p.read_text(encoding="utf-8").splitlines())) > MODULE_MAX_LINES
    }
    assert over == {}


def test_functions_stay_under_budget() -> None:
    over = []
    for path in _modules():
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                start = min([node.lineno, *(d.lineno for d in node.decorator_list)])
                length = (node.end_lineno or node.lineno) - start + 1
                if length > FUNCTION_MAX_LINES:
                    over.append(f"{_name(path)}:{node.name} ({length})")
    assert over == []


def test_tool_order_is_unchanged() -> None:
    """The split of ``_mcp_tool_schemas`` (#46) keeps the historical order."""
    assert [t.name for t in TOOL_SCHEMAS] == [
        "chess_create_game",
        "chess_create_lesson",
        "chess_view_state",
        "chess_list_games",
        "chess_get_elo",
        "chess_play_move",
        "chess_resign",
        "chess_offer_draw",
        "chess_agree_draw",
        "chess_decline_draw",
        "chess_get_raw_pgn",
        "chess_post_commentary",
        "chess_get_commentary",
        "chess_clock_state",
        "chess_clock_start",
        "chess_board_facts",
        "chess_analyze_position",
        "chess_analyze_game",
        "chess_get_my_mistakes",
        "chess_get_player_preferences",
        "chess_set_player_preferences",
        "chess_whoami",
        "chess_seat",
        "chess_set_board_annotations",
        "chess_clear_board_annotations",
        "chess_get_board_annotations",
        "chess_list_repertoire_chapters",
        "chess_explain_repertoire_position",
        "chess_coach_exercises",
        "chess_coach_start",
        "chess_coach_answer",
        "chess_coach_progress",
        "chess_coach_report",
    ]
