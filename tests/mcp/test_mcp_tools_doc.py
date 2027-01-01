"""docs/mcp-tools.json stays what the code generates ; every HTTP route has its MCP twin or a reason (#269)."""

from __future__ import annotations

import json
from pathlib import Path

from palamede_chessboard import mcp_chessboard_server, mcp_tools_doc
from palamede_chessboard._mcp_tool_handlers import TOOL_HANDLERS
from palamede_chessboard._mcp_tool_schemas import TOOL_SCHEMAS
from palamede_chessboard.viewer import openapi_doc, openapi_routes

TOOL_NAMES = [t.name for t in TOOL_SCHEMAS]


def test_committed_document_matches_the_code() -> None:
    """After a tool change : python -m palamede_chessboard.mcp_tools_doc, then commit."""
    committed = json.loads(mcp_tools_doc.DOC_PATH.read_text(encoding="utf-8"))
    assert committed == mcp_tools_doc.build_doc()


def test_write_produces_the_committed_bytes(tmp_path: Path) -> None:
    out = tmp_path / "mcp-tools.json"
    mcp_tools_doc.write(out)
    assert out.read_bytes() == mcp_tools_doc.DOC_PATH.read_bytes()


def test_every_http_route_has_its_tool_or_its_reason() -> None:
    """The routes are those of docs/openapi.json (same source as test_openapi_doc)."""
    routes = {(m, p) for p, ops in openapi_doc.build_app().openapi()["paths"].items() for m in ops}
    assert routes == set(openapi_routes.DOCS)
    with_tool, without = set(mcp_tools_doc.ROUTE_TOOLS), set(mcp_tools_doc.ROUTES_WITHOUT_TOOL)
    assert with_tool.isdisjoint(without)
    assert with_tool | without == routes


def test_committed_openapi_routes_match_committed_mcp_doc() -> None:
    """Direct parity between committed docs/openapi.json and docs/mcp-tools.json (#269)."""
    openapi = json.loads(openapi_doc.DOC_PATH.read_text(encoding="utf-8"))
    committed = json.loads(mcp_tools_doc.DOC_PATH.read_text(encoding="utf-8"))
    openapi_labels = sorted(
        mcp_tools_doc.route_label(method, path)
        for path, ops in openapi["paths"].items()
        for method in ops
    )
    assert committed["routes"] == openapi_labels

    twins = [entry["http"] for entry in committed["tools"] if entry["http"] is not None]
    assert len(twins) == len(set(twins)), "each HTTP route maps to at most one MCP tool"
    without = set(committed["routes_without_tool"])
    assert set(twins).isdisjoint(without)
    assert set(twins) | without == set(openapi_labels)

    for entry in committed["tools"]:
        if entry["http"] is None:
            note = entry["http_note"].strip()
            assert len(note) > 1 and note.endswith("."), entry["name"]


def test_every_tool_has_its_route_or_its_reason() -> None:
    twins = list(mcp_tools_doc.ROUTE_TOOLS.values())
    assert len(twins) == len(set(twins)), "one tool, one route"
    assert set(twins) <= set(TOOL_NAMES)
    without = set(mcp_tools_doc.TOOLS_WITHOUT_ROUTE)
    assert without.isdisjoint(twins)
    assert set(twins) | without == set(TOOL_NAMES)


def test_every_reason_is_said() -> None:
    for why in [
        *mcp_tools_doc.ROUTES_WITHOUT_TOOL.values(),
        *mcp_tools_doc.TOOLS_WITHOUT_ROUTE.values(),
    ]:
        stripped = why.strip()
        assert len(stripped) > 1 and stripped.endswith("."), why


def test_the_document_lists_the_tools_in_their_order_with_their_schema() -> None:
    doc = mcp_tools_doc.build_doc()
    assert [t["name"] for t in doc["tools"]] == TOOL_NAMES
    for entry, tool in zip(doc["tools"], TOOL_SCHEMAS, strict=True):
        assert entry["inputSchema"] == tool.inputSchema
        assert entry["description"] == tool.description
        assert (entry["http"] is None) == ("http_note" in entry)
    assert doc["routes"] == sorted(mcp_tools_doc.route_label(m, p) for m, p in openapi_routes.DOCS)
    assert set(doc["routes_without_tool"]) <= set(doc["routes"])


async def test_server_list_tools_and_handlers_match_documented_tools() -> None:
    """The live MCP server exposes the exact tools and handlers documented in docs/mcp-tools.json."""
    listed = await mcp_chessboard_server.list_tools()
    committed = json.loads(mcp_tools_doc.DOC_PATH.read_text(encoding="utf-8"))
    assert [t.name for t in listed] == TOOL_NAMES
    assert set(TOOL_HANDLERS) == set(TOOL_NAMES)
    assert [(t.name, t.description, t.inputSchema) for t in listed] == [
        (entry["name"], entry["description"], entry["inputSchema"]) for entry in committed["tools"]
    ]


def test_the_twins_are_the_same_operation() -> None:
    """Spot checks read in the handlers : a move, a seat, the clock, a lesson."""
    twin = mcp_tools_doc.http_twin
    assert twin("chess_play_move") == "POST /api/games/{game_id}/move"
    assert twin("chess_seat") == "GET /api/games/{game_id}/seat"
    assert twin("chess_clock_state") == "GET /api/clock"
    assert twin("chess_create_lesson") == "POST /api/lessons"
    assert twin("chess_board_facts") is None


def test_no_version_in_the_document() -> None:
    """No field for release-please to bump (#271) : the tools do not change at a release."""
    assert "version" not in json.dumps(mcp_tools_doc.build_doc())


def test_release_please_does_not_bump_mcp_tools_doc() -> None:
    """Counterpart to test_openapi_doc : docs/mcp-tools.json carries no version (#271)."""
    root = mcp_tools_doc.DOC_PATH.parents[1]
    config = json.loads((root / ".release-please-config.json").read_text(encoding="utf-8"))
    extra_paths = [
        item["path"] if isinstance(item, dict) else item
        for pkg in config["packages"].values()
        for item in pkg.get("extra-files", [])
    ]
    assert "docs/mcp-tools.json" not in extra_paths


def test_committed_document_has_no_tokens_or_local_paths() -> None:
    """Public contract document : no Bearer token literal and no machine-local paths."""
    raw = mcp_tools_doc.DOC_PATH.read_text(encoding="utf-8")
    assert "plm_" not in raw
    for forbidden in ("/home/", "/Users/", "C:\\"):
        assert forbidden not in raw
