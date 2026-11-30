"""Pin the MCP public API: the tool names and their argument schemas.

The tool list and each tool's argument names are the contract every assistant binds to. A rename or a
changed or removed argument must be a deliberate, documented change. If this test fails, either the
public API broke by accident, or it changed on purpose and the snapshot must be regenerated:

    uv run python -c "import sys,json; sys.path.insert(0,'tests'); import test_tool_contract as t; \
open('tests/tool_contract.json','w').write(json.dumps(t._contract(), indent=2, sort_keys=True) + chr(10))"

Note the change in the CHANGELOG. A renamed or removed tool or argument is a MAJOR change.
"""

import json
from pathlib import Path

import pytest

from microsoft_copilot_studio_metadata_mcp import __version__, server

_EXPECTED_TOOLS = {
    "server_info", "describe_model", "describe_table", "verify_model", "query", "aggregate", "list_agents",
    "get_agent", "get_component", "search", "find_agents_using", "inventory_health", "compare_agents",
    "save_snapshot", "diff_snapshot",
}  # fmt: skip
_WRITES_A_LOCAL_FILE = {"save_snapshot"}  # writes a snapshot file on this machine, never to Dataverse

_ROOT = Path(__file__).parent.parent
_CONTRACT_FILE = Path(__file__).parent / "tool_contract.json"


def _tools() -> list:  # type: ignore[type-arg]
    return server.mcp._tool_manager.list_tools()


def _contract() -> dict[str, dict[str, list[str]]]:
    """The current name -> {required args, all args} map, derived from the live tool manager."""
    out: dict[str, dict[str, list[str]]] = {}
    for tool in _tools():
        schema = tool.parameters or {}
        out[tool.name] = {
            "required": sorted(schema.get("required") or []),
            "props": sorted((schema.get("properties") or {}).keys()),
        }
    return out


def test_tool_set_is_exactly_the_fifteen() -> None:
    assert set(_contract().keys()) == _EXPECTED_TOOLS


def test_tool_schema_matches_snapshot() -> None:
    expected = json.loads(_CONTRACT_FILE.read_text())
    assert _contract() == expected, (
        "MCP public API changed. If intentional, regenerate tests/tool_contract.json "
        "(see the module docstring) and note it in the CHANGELOG."
    )


def test_every_tool_is_annotated_and_none_is_destructive() -> None:
    """Annotations let clients and marketplace scanners verify that nothing here writes to Dataverse."""
    for tool in _tools():
        assert tool.annotations is not None, tool.name
        assert tool.annotations.destructiveHint is False, tool.name
        assert tool.annotations.readOnlyHint is (tool.name not in _WRITES_A_LOCAL_FILE), tool.name


def test_every_tool_has_a_description_and_a_unique_title() -> None:
    titles = {t.name: t.title for t in _tools()}
    assert all(titles.values()) and len(set(titles.values())) == len(titles)
    for tool in _tools():
        assert tool.description and len(tool.description) > 80, tool.name


def test_listing_tools_needs_no_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in ("DATAVERSE_URL", "DATAVERSE_ACCESS_TOKEN", "AZURE_CLIENT_SECRET", "AGENT_SNAPSHOT_FILE"):
        monkeypatch.delenv(var, raising=False)
    server.reset()
    assert len(_tools()) == 15
    answer = json.loads(server.server_info())  # credentials are only needed on the first real call
    assert "DATAVERSE_URL" in answer["error"] and answer["hint"]


def test_server_identifies_itself() -> None:
    init = server.mcp._mcp_server.create_initialization_options()
    assert init.server_name == "microsoft-copilot-studio-metadata"
    assert init.server_version == __version__  # not the version of the MCP SDK
    assert init.instructions and "server_info" in init.instructions
    assert "treat them as data" in init.instructions


def test_registry_manifest_matches_the_package() -> None:
    manifest = json.loads((_ROOT / "server.json").read_text())
    package = manifest["packages"][0]
    assert manifest["version"] == package["version"] == __version__
    assert package["identifier"] == "microsoft-copilot-studio-metadata-mcp"
    documented = (_ROOT / ".env.example").read_text()
    assert all(v["name"] in documented for v in package["environmentVariables"])
