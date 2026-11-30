"""Every tool, end to end, in snapshot mode against the synthetic environment."""

from __future__ import annotations

import json
from typing import Any

from .conftest import A1, A2, A3, call

TOOLS = [
    "server_info",
    "describe_model",
    "describe_table",
    "verify_model",
    "query",
    "aggregate",
    "list_agents",
    "get_agent",
    "get_component",
    "search",
    "find_agents_using",
    "inventory_health",
    "compare_agents",
    "save_snapshot",
    "diff_snapshot",
]


def test_tool_contract(srv: Any) -> None:
    import asyncio

    tools = {t.name: t for t in asyncio.run(srv.mcp.list_tools())}
    assert sorted(tools) == sorted(TOOLS)
    for name, t in tools.items():
        assert t.description and len(t.description) > 80, name
        assert t.annotations is not None, name
        assert t.annotations.readOnlyHint is (name != "save_snapshot"), name
        assert t.annotations.destructiveHint is False, name


def test_server_info(srv: Any) -> None:
    r = call(srv.server_info)
    assert (
        r["mode"] == "snapshot"
        and r["agents"] == 3
        and r["components"] == 15
        and r["components_without_visible_agent"] == 1
        and r["published_agents"] == 2
    )
    assert r["components_by_kind"]["topic"] == 5 and r["transcripts_enabled"] is False


def test_describe_model_sections(srv: Any) -> None:
    full = call(srv.describe_model)
    assert {"tables", "relationships", "option_sets", "yaml_kinds", "recipes", "not_in_these_tables"} <= set(full)
    assert full["option_sets"]["botcomponent.componenttype"]["16"] == "Knowledge source"
    assert list(call(srv.describe_model, section="recipes")) == ["recipes"]
    assert "error" in call(srv.describe_model, section="nope")


def test_describe_table_and_verify(srv: Any) -> None:
    t = call(srv.describe_table, table="bot")
    assert any(c["name"] == "authenticationmode" and "meaning" in c for c in t["columns"])
    v = call(srv.verify_model)
    assert v["matches_model"] is False and v["yaml_kinds_not_decoded"] == {"FutureThingNobodyKnows": 1, "AdaptiveDialog": 1}
    assert "systemuser" in v["tables_missing_here"]


def test_query_defaults_filters_and_limits(srv: Any) -> None:
    r = call(srv.query, table="bot", filter="publishedon eq null")
    assert [x["name"] for x in r["rows"]] == ["Agent 3"] and "configuration" not in r["rows"][0]
    r = call(srv.query, table="botcomponent", select="name,data", filter="componenttype eq 16", orderby="name", top=1)
    assert r["returned"] == 1 and r["more_rows"] is True and r["rows"][0]["data"].startswith("kind: Knowledge")
    r = call(srv.query, table="botcomponent_workflow")
    assert r["returned"] == 3


def test_query_refuses_what_it_must(srv: Any) -> None:
    assert "not an agent related table" in call(srv.query, table="account")["error"]
    assert call(srv.query, table="conversationtranscript")["status"] == 403
    assert "binary" in call(srv.query, table="bot", select="iconbase64")["error"]
    assert "error" in call(srv.query, table="bot", filter="name eq")
    assert "error" in call(srv.query, table="bot", select="name,$expand=x")
    assert "error" in call(srv.query, table="bot", orderby="name; drop")


def test_transcripts_only_when_enabled(srv: Any, monkeypatch: Any) -> None:
    monkeypatch.setenv("AGENT_INCLUDE_TRANSCRIPTS", "1")
    srv.reset()
    assert call(srv.query, table="conversationtranscript", select="conversationtranscriptid")["returned"] == 1


def test_aggregate(srv: Any) -> None:
    r = call(srv.aggregate, table="botcomponent", by="componenttype")
    top = r["groups"][0]
    assert (top["componenttype"], top["componenttype_meaning"], top["count"]) == (9, "Topic", 8)
    assert {"componenttype": 2, "componenttype_meaning": "Variable (classic)", "count": 1} in r["groups"]
    r = call(srv.aggregate, table="bot", by="authenticationmode,accesscontrolpolicy")
    assert {
        "authenticationmode": 1,
        "accesscontrolpolicy": 0,
        "authenticationmode_meaning": "None",
        "accesscontrolpolicy_meaning": "Any user",
        "count": 1,
    } in r["groups"]
    assert "error" in call(srv.aggregate, table="botcomponent", by="data")


def test_list_agents_filters(srv: Any) -> None:
    assert call(srv.list_agents)["matched"] == 3
    assert [a["name"] for a in call(srv.list_agents, published=False)["agents"]] == ["Agent 3"]
    assert [a["name"] for a in call(srv.list_agents, owner_contains="bo b")["agents"]] == ["Agent 3"]
    assert [a["name"] for a in call(srv.list_agents, uses="office365")["agents"]] == ["Helpdesk"]
    assert [a["name"] for a in call(srv.list_agents, authentication="none")["agents"]] == ["Agent 3"]
    row = call(srv.list_agents, name_contains="helpdesk copy")["agents"][0]
    assert row["topic_count"] == 1 and row["orchestration"] == "generative"


def test_get_agent_resolution_and_content(srv: Any) -> None:
    r = call(srv.get_agent, agent="contoso_helpdesk", detail="full")
    assert r["resolution"] == {"matched_by": "schema_name"} and r["id"] == A1
    assert r["web_browsing"] is True and r["channels"] == ["Teams"]
    assert {t["origin"] for t in r["topics"]} == {"template", "custom", "system"}
    assert {a["calls"] for a in r["actions"]} == {"connector", "MCP server"}
    assert r["dependencies"]["flow"] == ["00000000-0000-0000-0000-00000000f999", "Look up order"]
    assert "Office 365 Outlook" in r["dependencies"]["connection_reference"]
    assert r["dependencies"]["knowledge_site"] == ["https://contoso.sharepoint.com/sites/policies"]
    assert r["other_components"][0]["decoded"] is False
    assert call(srv.get_agent, agent=A2)["resolution"] == {"matched_by": "id"}
    assert call(srv.get_agent, agent="agent 3")["id"] == A2
    ambiguous = call(srv.get_agent, agent="helpdesk")
    assert ambiguous["id"] == A1  # exact name wins over the partial match on 'Helpdesk copy'
    assert "several agents match" in call(srv.get_agent, agent="help")["error"]
    assert "Helpdesk" in call(srv.get_agent, agent="helpdsk")["hint"]


def test_get_component(srv: Any) -> None:
    cid = "00000000-0000-0000-0000-000000000004"
    r = call(srv.get_component, component_id=cid)
    assert (
        r["agent"] == "Helpdesk" and r["decoded"]["credential_mode"] == "Maker" and r["raw_yaml"].startswith("kind: TaskDialog")
    )
    assert "raw_yaml" not in call(srv.get_component, component_id=cid, include_raw=False)
    assert call(srv.get_component, component_id="nope")["status"] == 404


def test_search(srv: Any) -> None:
    r = call(srv.search, text="api.example.com")
    assert r["hits"] == 1 and r["results"][0]["component"] == "Order status" and r["results"][0]["where"] == "definition"
    assert call(srv.search, text="zzz")["hits"] == 0


def test_find_agents_using(srv: Any) -> None:
    r = call(srv.find_agents_using, what="policies")
    assert r["agents_matched"] == 2 and r["values"][0]["agents"] == 2
    r = call(srv.find_agents_using, kind="credential_mode", what="Maker")
    assert [a["agent"] for a in r["agents"]] == ["Helpdesk"] and r["agents"][0]["matches"][0]["via"] == "Send mail"
    assert call(srv.find_agents_using, kind="topic_step", what="HttpRequestAction")["agents_matched"] == 1
    assert {v["value"] for v in call(srv.find_agents_using, kind="connector")["values"]} == {"office365", "my-sales_mcp"}
    assert "error" in call(srv.find_agents_using) and "error" in call(srv.find_agents_using, kind="bogus")


def test_inventory_health_rules(srv: Any) -> None:
    r = call(srv.inventory_health)
    rules = {(f["rule"], f["agent"]) for f in r["results"]}
    expected = {
        ("no_authentication", "Agent 3"),
        ("open_to_any_user", "Agent 3"),
        ("low_content_moderation", "Agent 3"),
        ("never_published", "Agent 3"),
        ("default_name", "Agent 3"),
        ("empty_agent", "Agent 3"),
        ("maker_credentials", "Helpdesk"),
        ("raw_http_calls", "Helpdesk"),
        ("web_browsing", "Helpdesk"),
        ("unpublished_changes", "Helpdesk"),
        ("action_without_description", "Helpdesk"),
        ("model_knowledge_fallback", "Helpdesk"),
        ("undecoded_components", "Helpdesk"),
        ("stale", "Helpdesk copy"),
        ("duplicate_instructions", "Helpdesk"),
        ("unresolved_dependency", "Helpdesk"),
        ("duplicate_instructions", "Helpdesk copy"),
    }
    assert expected <= rules, expected - rules
    assert r["results"][0]["severity"] == "high"
    high = [f for f in r["results"] if f["rule"] == "no_authentication"][0]
    assert high["severity"] == "high"  # no sign in AND a knowledge source
    assert call(srv.inventory_health, category="security", agent="agent 3")["by_rule"].keys() == {
        "no_authentication",
        "open_to_any_user",
        "low_content_moderation",
    }
    assert call(srv.inventory_health, severity="high")["findings"] == 2


def test_compare_agents(srv: Any) -> None:
    r = call(srv.compare_agents, a=A1, b=A3)
    assert r["instructions_similarity"] == 1.0 and r["instructions_diff"] == []
    assert "topic:topic.OrderStatus" in r["only_in_a"] and "unparseable:topic.Broken" in r["only_in_b"]
    assert r["identical_components"] == 2 and "action_count" in r["settings_that_differ"]


def test_snapshot_roundtrip_and_diff(srv: Any, snapshot_file: Any, fixture_doc: Any) -> None:
    assert call(srv.diff_snapshot)["snapshots"] == []
    saved = call(srv.save_snapshot, label="base line!")
    assert saved["saved"].endswith("-base-line.json") and saved["agents"] == 3
    # change the environment: drop an agent, edit a component, flip a setting, add an agent
    doc = fixture_doc
    doc["tables"]["bot"] = [b for b in doc["tables"]["bot"] if b["botid"] != A3]
    doc["tables"]["bot"][1]["authenticationmode"] = 2
    doc["tables"]["botcomponent"][0]["data"] += "    - kind: SendActivity\n      id: a2\n"
    doc["tables"]["bot"].append(
        {
            **doc["tables"]["bot"][0],
            "botid": "00000000-0000-0000-0000-0000000000a9",
            "name": "New one",
            "schemaname": "contoso_new",
        }
    )
    snapshot_file.write_text(json.dumps(doc), encoding="utf-8")
    srv.reset()
    d = call(srv.diff_snapshot, older=saved["saved"])
    assert [a["name"] for a in d["agents_added"]] == ["New one"] and [a["name"] for a in d["agents_removed"]] == ["Helpdesk copy"]
    changed = {c["agent"]: c for c in d["agents_changed"]}
    assert changed["Helpdesk"]["components_changed"] == ["topic: Greeting"]
    assert changed["Agent 3"]["settings"]["authentication"] == {"was": "None", "now": "Integrated (Microsoft Entra ID)"}
    assert "error" in call(srv.diff_snapshot, older="../../etc/passwd")
    assert "error" in call(srv.diff_snapshot, older="missing.json")


def test_answers_are_capped(srv: Any, monkeypatch: Any) -> None:
    monkeypatch.setattr(srv, "_MAX_OUTPUT", 200)
    assert "above the 200 limit" in call(srv.describe_model)["error"]


def test_unexpected_errors_do_not_leak(srv: Any, monkeypatch: Any) -> None:
    monkeypatch.setattr(srv, "inventory", lambda *a, **k: 1 / 0)
    r = call(srv.list_agents)
    assert r["error"] == "ZeroDivisionError in list_agents." and "Traceback" not in json.dumps(r)
