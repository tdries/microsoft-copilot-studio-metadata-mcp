"""A synthetic environment: three invented agents that exercise every decoder and rule."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from microsoft_copilot_studio_metadata_mcp import server

A1, A2, A3 = (
    "00000000-0000-0000-0000-0000000000a1",
    "00000000-0000-0000-0000-0000000000a2",
    "00000000-0000-0000-0000-0000000000a3",
)
FLOW = "00000000-0000-0000-0000-00000000f100"
CONN = "00000000-0000-0000-0000-00000000c100"
GONE_FLOW = "00000000-0000-0000-0000-00000000f999"

TOPIC_GREETING = """kind: AdaptiveDialog
beginDialog:
  kind: OnRecognizedIntent
  id: main
  intent:
    displayName: Greeting
    triggerQueries:
      - Hello
      - Good morning
  actions:
    - kind: SendActivity
      id: a1
      activity: Hi there
"""
TOPIC_CUSTOM = """kind: AdaptiveDialog
beginDialog:
  kind: OnRecognizedIntent
  id: main
  intent:
    triggerQueries:
      - order status
  actions:
    - kind: Question
      id: q1
      variable: Topic.OrderId
    - kind: ConditionGroup
      id: c1
      conditions:
        - id: c1a
          actions:
            - kind: HttpRequestAction
              id: h1
              url: https://api.example.com/orders
            - kind: InvokeFlowAction
              id: f1
              flowId: 00000000-0000-0000-0000-00000000f100
      elseActions:
        - kind: BeginDialog
          id: b1
          dialog: contoso_helpdesk.topic.Escalate
"""
TOPIC_SYSTEM = (
    "kind: AdaptiveDialog\nbeginDialog:\n  kind: OnError\n  id: main\n  actions:\n    - kind: SendActivity\n      id: s\n"
)
ACTION_MAKER = """kind: TaskDialog
modelDisplayName: Send mail
modelDescription: Sends an email to the customer
action:
  kind: InvokeConnectorTaskAction
  connectionReference: contoso_helpdesk.shared_office365.1dcc5e060b6649ef
  connectionProperties:
    mode: Maker
  operationId: SendEmailV2
inputs:
  - kind: AutomaticTaskInput
    propertyName: To
    description: recipient
outputs:
  - propertyName: MessageId
"""
ACTION_MCP = """kind: TaskDialog
modelDisplayName: Sales tools
action:
  kind: InvokeExternalAgentTaskAction
  connectionReference: contoso_helpdesk.shared_my-2dsales-5fmcp-5f03cf9b1306e01dd3
  connectionProperties:
    mode: Invoker
  operationDetails:
    kind: ModelContextProtocolMetadata
    operationId: InvokeMCP
"""
GPT = (
    "kind: GptComponentMetadata\ndisplayName: Helpdesk\ninstructions: "
    + "Answer helpdesk questions from the policy library and always cite the policy. " * 2
    + "\ngptCapabilities:\n  webBrowsing: true\nconversationStarters:\n  - title: Reset\n    text: How do I reset my password?\n"
)
KNOWLEDGE = "kind: KnowledgeSourceConfiguration\nsource:\n  kind: SharePointSearchSource\n  site: https://contoso.sharepoint.com/sites/policies\n"
UNKNOWN = "kind: FutureThingNobodyKnows\nsomething: 1\n"


def bot(i: str, name: str, schema: str, **kw: Any) -> dict[str, Any]:
    row = {
        "botid": i,
        "name": name,
        "schemaname": schema,
        "authenticationmode": 2,
        "authenticationtrigger": 1,
        "accesscontrolpolicy": 1,
        "publishedon": "2026-03-01T10:00:00Z",
        "createdon": "2026-01-01T10:00:00Z",
        "modifiedon": "2026-03-01T09:00:00Z",
        "language": 1033,
        "template": "default-2.1.0",
        "statecode": 0,
        "statuscode": 1,
        "ismanaged": False,
        "_ownerid_value": "00000000-0000-0000-0000-0000000000u1",
        "_ownerid_value_label": "Ada Maker",
        "configuration": json.dumps(
            {
                "$kind": "BotConfiguration",
                "aISettings": {"useModelKnowledge": True, "contentModeration": "High"},
                "settings": {"GenerativeActionsEnabled": True},
            }
        ),
        "applicationmanifestinformation": json.dumps({"teams": {"version": "1.0"}}),
        "synchronizationstatus": "",
    }
    row.update(kw)
    return row


def comp(i: int, bot_id: str, schema: str, name: str, ctype: int, data: str | None, **kw: Any) -> dict[str, Any]:
    row = {
        "botcomponentid": f"00000000-0000-0000-0000-{i:012d}",
        "name": name,
        "schemaname": schema,
        "componenttype": ctype,
        "data": data,
        "description": None,
        "createdon": "2026-01-01T10:00:00Z",
        "modifiedon": "2026-02-01T10:00:00Z",
        "_parentbotid_value": bot_id,
    }
    row.update(kw)
    return row


def build() -> dict[str, Any]:
    bots = [
        bot(A1, "Helpdesk", "contoso_helpdesk"),
        bot(
            A2,
            "Agent 3",
            "contoso_agent3",
            authenticationmode=1,
            accesscontrolpolicy=0,
            publishedon=None,
            _ownerid_value_label="Bo Builder",
            configuration=json.dumps({"aISettings": {"contentModeration": "Low"}}),
        ),
        bot(A3, "Helpdesk copy", "contoso_helpdeskcopy", modifiedon="2025-01-01T09:00:00Z", publishedon="2025-01-02T09:00:00Z"),
    ]
    comps = [
        comp(1, A1, "contoso_helpdesk.topic.Greeting", "Greeting", 9, TOPIC_GREETING),
        comp(2, A1, "contoso_helpdesk.topic.OrderStatus", "Order status", 9, TOPIC_CUSTOM, modifiedon="2026-04-01T10:00:00Z"),
        comp(3, A1, "contoso_helpdesk.topic.OnError", "On error", 9, TOPIC_SYSTEM),
        comp(4, A1, "contoso_helpdesk.action.SendMail", "Send mail", 9, ACTION_MAKER),
        comp(5, A1, "contoso_helpdesk.action.Sales", "Sales tools", 9, ACTION_MCP),
        comp(6, A1, "contoso_helpdesk.gpt.default", "Helpdesk", 15, GPT),
        comp(7, A1, "contoso_helpdesk.knowledge.policies", "Policies", 16, KNOWLEDGE),
        comp(8, A1, "contoso_helpdesk.file.handbook", "handbook.pdf", 14, None, filedata_name="handbook.pdf"),
        comp(9, A1, "contoso_helpdesk.future.x", "Future", 99, UNKNOWN),
        comp(10, A2, "contoso_agent3.topic.Greeting", "Greeting", 9, TOPIC_GREETING),
        comp(11, A2, "contoso_agent3.knowledge.policies", "Policies", 16, KNOWLEDGE),
        comp(12, A3, "contoso_helpdeskcopy.gpt.default", "Helpdesk", 15, GPT, modifiedon="2025-01-01T09:00:00Z"),
        comp(13, A3, "contoso_helpdeskcopy.topic.Greeting", "Greeting", 9, TOPIC_GREETING, modifiedon="2025-01-01T09:00:00Z"),
        comp(15, None, "legacy.variable", "Classic variable", 2, None),
        comp(
            14,
            A3,
            "contoso_helpdeskcopy.topic.Broken",
            "Broken",
            9,
            "kind: AdaptiveDialog\n  bad: [unclosed",
            modifiedon="2025-01-01T09:00:00Z",
        ),
    ]
    return {
        "exportedAt": "2026-06-01T00:00:00Z",
        "instance": "https://contoso.crm4.dynamics.com",
        "tables": {
            "bot": bots,
            "botcomponent": comps,
            "botcomponent_workflow": [
                {"botcomponentid": comps[1]["botcomponentid"], "workflowid": FLOW},
                {"botcomponentid": comps[1]["botcomponentid"], "workflowid": FLOW},  # duplicate
                {"botcomponentid": comps[3]["botcomponentid"], "workflowid": GONE_FLOW},
            ],
            "botcomponent_connectionreference": [{"botcomponentid": comps[3]["botcomponentid"], "connectionreferenceid": CONN}],
            "workflow": [{"workflowid": FLOW, "name": "Look up order", "category": 5}],
            "connectionreference": [
                {
                    "connectionreferenceid": CONN,
                    "connectionreferencedisplayname": "Office 365 Outlook",
                    "connectorid": "/providers/Microsoft.PowerApps/apis/shared_office365",
                }
            ],
            "conversationtranscript": [{"conversationtranscriptid": "t1", "content": "secret"}],
        },
    }


@pytest.fixture()
def fixture_doc() -> dict[str, Any]:
    return build()


@pytest.fixture()
def snapshot_file(tmp_path: Path, fixture_doc: dict[str, Any]) -> Path:
    path = tmp_path / "env.json"
    path.write_text(json.dumps(fixture_doc), encoding="utf-8")
    return path


@pytest.fixture()
def srv(snapshot_file: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    for key in ("DATAVERSE_URL", "DATAVERSE_ACCESS_TOKEN", "AZURE_CLIENT_SECRET", "AGENT_INCLUDE_TRANSCRIPTS", "DATAVERSE_AUTH"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("AGENT_SNAPSHOT_FILE", str(snapshot_file))
    monkeypatch.setenv("AGENT_SNAPSHOT_DIR", str(tmp_path / "snaps"))
    server.reset()
    yield server
    server.reset()


def call(tool: Any, **kwargs: Any) -> Any:
    return json.loads(tool(**kwargs))
