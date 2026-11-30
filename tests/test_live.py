"""Opt in check against a real Dataverse environment.

    DATAVERSE_LIVE=1 DATAVERSE_URL=https://yourorg.crm4.dynamics.com uv run pytest tests/test_live.py -s

Uses whatever auth the environment variables select (Azure CLI by default). Reads only.
"""

from __future__ import annotations

import json
import os

import pytest

from microsoft_copilot_studio_metadata_mcp import server

pytestmark = [pytest.mark.live, pytest.mark.skipif(os.environ.get("DATAVERSE_LIVE") != "1", reason="set DATAVERSE_LIVE=1")]


def test_live_environment() -> None:
    server.reset()
    info = json.loads(server.server_info())
    assert "error" not in info, info
    print(f"\n{info['agents']} agents, {info['components']} components, warnings: {info['warnings']}")
    report = json.loads(server.verify_model())
    assert "error" not in report, report
    print(
        json.dumps(
            {
                k: report[k]
                for k in (
                    "matches_model",
                    "tables_missing_here",
                    "tables_here_unknown_to_model",
                    "yaml_kinds_not_decoded",
                    "unreadable",
                )
            },
            indent=2,
        )
    )
    rows = json.loads(server.query(table="bot", select="name,publishedon", top=5))
    assert "error" not in rows, rows
    if info["agents"]:
        first = json.loads(server.list_agents(limit=1))["agents"][0]
        assert "error" not in json.loads(server.get_agent(agent=first["id"]))
    health = json.loads(server.inventory_health())
    assert "error" not in health, health
    print("health:", health["by_rule"])
