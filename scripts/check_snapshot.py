"""Run every tool against a snapshot file and print counts only, never names or texts.

    AGENT_SNAPSHOT_FILE=.local/real-export.json uv run python scripts/check_snapshot.py

A quick regression check on real data after changing a decoder or a rule.
"""

from __future__ import annotations

import json
from collections import Counter
from typing import Any

from microsoft_copilot_studio_metadata_mcp import server as s


def call(name: str, **kwargs: Any) -> Any:
    return json.loads(getattr(s, name)(**kwargs))


def main() -> None:
    info = call("server_info")
    print("agents", info["agents"], "components", info["components"], info["components_by_kind"])
    print("published", info["published_agents"], "without visible agent", info["components_without_visible_agent"])
    print("warnings", len(info["warnings"]))
    verify = call("verify_model")
    print("yaml kinds", verify["yaml_kinds_seen"], "not decoded", verify["yaml_kinds_not_decoded"])
    agents = call("list_agents")["agents"]
    print("authentication", dict(Counter(a["authentication"] for a in agents)))
    print("access", dict(Counter(a["access"] for a in agents)))
    print("orchestration", dict(Counter(a["orchestration"] for a in agents)))
    for label, key in (
        ("with knowledge", "knowledge_source_count"),
        ("with actions", "action_count"),
        ("with custom topics", "custom_topic_count"),
    ):
        print(label, sum(1 for a in agents if a[key]))
    for kind in ("connector", "action_kind", "credential_mode", "knowledge_type", "flow", "dataverse_search", "model"):
        found = call("find_agents_using", kind=kind)
        values = found["values"] if kind in ("action_kind", "credential_mode", "knowledge_type") else len(found["values"])
        print(f"uses {kind}: {found['agents_matched']} agents,", values)
    health = call("inventory_health")
    print("health", health["by_severity"], health["by_rule"])
    print(
        "component types",
        [(g["componenttype"], g["count"]) for g in call("aggregate", table="botcomponent", by="componenttype")["groups"]],
    )
    if agents:
        full = call("get_agent", agent=agents[0]["id"], detail="full")
        print("get_agent ok:", "error" not in full, "sections:", sorted(k for k in full if isinstance(full[k], (list, dict)))[:8])


if __name__ == "__main__":
    main()
