from microsoft_copilot_studio_metadata_mcp import decode

from . import conftest as fx


def test_connector_names() -> None:
    f = decode.connector_from_reference
    assert f("cr1_x.shared_office365.1dcc5e060b6649ef9ea6") == "office365"
    assert f("cr1_x.shared_my-2dsales-5fmcp-5f03cf9b1306e01dd3-5f081") == "my-sales_mcp"
    assert f("cr1_x.shared_teams.8c41519837104963acf7") == "teams"
    assert f("no connector here") is None
    assert f(None) is None


def test_topic_walks_nested_steps() -> None:
    d = decode.decode_component({"componenttype": 9, "schemaname": "contoso_helpdesk.topic.OrderStatus", "data": fx.TOPIC_CUSTOM})
    assert d["is"] == "topic" and d["origin"] == "custom" and d["trigger"] == "OnRecognizedIntent"
    assert d["step_kinds"] == {
        "Question": 1,
        "ConditionGroup": 1,
        "HttpRequestAction": 1,
        "InvokeFlowAction": 1,
        "BeginDialog": 1,
    }
    assert d["http_urls"] == ["https://api.example.com/orders"] and d["flows"] == [fx.FLOW]
    assert d["redirects_to"] == ["contoso_helpdesk.topic.Escalate"] and d["trigger_phrases"] == ["order status"]


def test_topic_origin() -> None:
    assert decode.decode_component({"schemaname": "a.topic.Greeting", "data": fx.TOPIC_GREETING})["origin"] == "template"
    assert decode.decode_component({"schemaname": "a.topic.Whatever", "data": fx.TOPIC_SYSTEM})["origin"] == "system"


def test_action_credentials_and_mcp() -> None:
    maker = decode.decode_component({"data": fx.ACTION_MAKER})
    assert (maker["calls"], maker["connector"], maker["operation"], maker["credential_mode"]) == (
        "connector",
        "office365",
        "SendEmailV2",
        "Maker",
    )
    assert maker["inputs"][0]["name"] == "To" and maker["outputs"] == ["MessageId"]
    mcp = decode.decode_component({"data": fx.ACTION_MCP})
    assert mcp["calls"] == "MCP server" and mcp["connector"] == "my-sales_mcp" and mcp["credential_mode"] == "Invoker"


def test_instructions_knowledge_file() -> None:
    g = decode.decode_component({"data": fx.GPT})
    assert g["is"] == "instructions" and g["web_browsing"] is True and g["instruction_chars"] > 80
    k = decode.decode_component({"data": fx.KNOWLEDGE})
    assert k["source_type"] == "SharePoint" and k["site"].endswith("/sites/policies")
    assert decode.decode_component({"componenttype": 14, "data": None, "filedata_name": "a.pdf"}) == {
        "kind": None,
        "is": "file",
        "decoded": True,
        "file_name": "a.pdf",
    }


def test_never_raises_on_odd_input() -> None:
    assert decode.decode_component({"data": fx.UNKNOWN})["decoded"] is False
    assert decode.decode_component({"data": "kind: AdaptiveDialog\n  bad: [unclosed"})["is"] == "unparseable"
    assert decode.decode_component({"data": "kind: AdaptiveDialog\nbeginDialog: 7"})["step_count"] == 0
    assert decode.decode_component({"data": "kind: TaskDialog\naction: nope\ninputs: 3"})["calls"] == "Unknown"
    assert decode.decode_component({})["is"] == "empty"
    assert decode.decode_component({"data": "- just\n- a list"})["decoded"] is False
    assert decode.load_json("{broken") == {} and decode.load_yaml("x" * 3_000_000) is None
    assert decode.decode_bot_settings({"configuration": "not json"})["model_knowledge"] is None


def test_classic_components_are_named_not_guessed() -> None:
    d = decode.decode_component({"componenttype": 6, "data": "some classic payload"})
    assert d["is"] == "classic component" and d["decoded"] is True
