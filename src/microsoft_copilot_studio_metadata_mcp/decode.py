"""Decoders for the JSON and YAML that Copilot Studio stores inside Dataverse columns.

Everything here is defensive: the YAML in ``botcomponent.data`` is undocumented, so a decoder
never raises on an unexpected shape and never guesses. Unknown kinds come back as
``{"kind": ..., "decoded": False}`` so the caller can show the raw text instead.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from typing import Any

import yaml

from .model import SYSTEM_TRIGGERS, TEMPLATE_TOPICS, YAML_KINDS

_KIND_LINE = re.compile(r"^\s*kind:\s*([A-Za-z0-9_]+)", re.MULTILINE)
_HEX_ESCAPE = re.compile(r"-([0-9a-f]{2})")
_HASH_TAIL = re.compile(r"[_.-][0-9a-f]{12,}.*$")
_MAX_YAML_BYTES = 2_000_000


def load_json(value: Any) -> Any:
    """Parse a JSON column. Returns {} for empty or broken values."""
    if isinstance(value, (dict, list)):
        return value
    if not isinstance(value, str) or not value.strip():
        return {}
    try:
        return json.loads(value)
    except ValueError:
        return {}


def load_yaml(text: Any) -> Any:
    """Parse a data column with the safe loader. Returns None when it is not parseable."""
    if not isinstance(text, str) or not text.strip() or len(text) > _MAX_YAML_BYTES:
        return None
    try:
        return yaml.safe_load(text)
    except Exception:  # YAMLError, but also ValueError (impossible dates) and RecursionError (deep nesting)
        return None


def yaml_kind(text: Any) -> str | None:
    """The top level kind of a data column, without parsing the whole document."""
    if not isinstance(text, str):
        return None
    first = text.lstrip().split("\n", 1)[0]
    m = _KIND_LINE.match(first) or _KIND_LINE.search(text[:400])
    return m.group(1) if m else None


def get(obj: Any, *path: str, default: Any = None) -> Any:
    for key in path:
        if not isinstance(obj, dict) or key not in obj:
            return default
        obj = obj[key]
    return obj


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def connector_from_reference(reference: Any) -> str | None:
    """'contoso_x.shared_office365.1dcc...' -> 'office365'; custom connector names are unescaped.

    Copilot Studio escapes characters as -XX (hex): 'shared_my-2dapi-5f03cf...' -> 'my-api'.
    """
    if not isinstance(reference, str) or "shared_" not in reference:
        return None
    tail = reference.split("shared_", 1)[1]
    tail = _HEX_ESCAPE.sub(lambda m: chr(int(m.group(1), 16)), tail)
    tail = _HASH_TAIL.sub("", tail)
    return tail.strip("._- ") or None


def _walk_steps(steps: Any, kinds: Counter[str], facts: dict[str, list[Any]], depth: int = 0) -> None:
    if not isinstance(steps, list) or depth > 40:
        return
    for step in steps:
        if not isinstance(step, dict):
            continue
        kind = str(step.get("kind") or "Unknown")
        kinds[kind] += 1
        if kind in ("BeginDialog", "ReplaceDialog") and step.get("dialog"):
            facts["redirects_to"].append(str(step["dialog"]))
        if kind == "InvokeFlowAction" and step.get("flowId"):
            facts["flows"].append(str(step["flowId"]))
        if kind == "InvokeConnectorAction":
            facts["connection_references"].append(str(step.get("connectionReference") or ""))
            facts["operations"].append(str(step.get("operationId") or ""))
        if kind == "HttpRequestAction" and step.get("url"):
            facts["http_urls"].append(str(step["url"])[:200])
        if kind == "Question" and step.get("variable"):
            facts["asks_for"].append(str(step["variable"]))
        for variable_key in ("variable", "itemsVariable"):
            if isinstance(step.get(variable_key), str):
                facts["variables"].append(step[variable_key])
        for branch_key in ("actions", "elseActions"):
            _walk_steps(step.get(branch_key), kinds, facts, depth + 1)
        for condition in as_list(step.get("conditions")):
            if isinstance(condition, dict):
                _walk_steps(condition.get("actions"), kinds, facts, depth + 1)


def decode_topic(doc: dict[str, Any], schemaname: str = "") -> dict[str, Any]:
    begin = as_dict(doc.get("beginDialog"))
    trigger = str(begin.get("kind") or "Unknown")
    kinds: Counter[str] = Counter()
    facts: dict[str, list[Any]] = {
        k: [] for k in ("redirects_to", "flows", "connection_references", "operations", "http_urls", "asks_for", "variables")
    }
    _walk_steps(begin.get("actions"), kinds, facts)
    suffix = schemaname.rsplit(".topic.", 1)[-1] if ".topic." in schemaname else ""
    if trigger in SYSTEM_TRIGGERS:
        origin = "system"
    elif suffix in TEMPLATE_TOPICS:
        origin = "template"
    else:
        origin = "custom"
    phrases = get(begin, "intent", "triggerQueries", default=[]) or []
    return {
        "kind": "AdaptiveDialog",
        "is": "topic",
        "decoded": True,
        "trigger": trigger,
        "origin": origin,
        "trigger_phrases": [str(p) for p in phrases][:50] if isinstance(phrases, list) else [],
        "model_description": doc.get("modelDescription"),
        "step_count": sum(kinds.values()),
        "step_kinds": dict(kinds.most_common()),
        "uses_generative_answers": kinds.get("SearchAndSummarizeContent", 0) > 0,
        "asks_sign_in": kinds.get("OAuthInput", 0) > 0,
        **{k: sorted({v for v in vals if v}) for k, vals in facts.items()},
    }


_ACTION_KIND_LABELS = {
    "InvokeConnectorTaskAction": "connector",
    "InvokeFlowTaskAction": "cloud flow",
    "InvokeExternalAgentTaskAction": "external agent or MCP server",
    "InvokeConnectedAgentTaskAction": "connected agent",
    "InvokeCustomModelTaskAction": "AI Builder prompt or model",
    "InvokeSkillTaskAction": "skill",
    "InvokeAIPluginTaskAction": "AI plugin",
}


def decode_action(doc: dict[str, Any]) -> dict[str, Any]:
    action = as_dict(doc.get("action"))
    kind = str(action.get("kind") or "Unknown")
    details = as_dict(action.get("operationDetails"))
    reference = action.get("connectionReference")
    is_mcp = details.get("kind") == "ModelContextProtocolMetadata"
    inputs = [i for i in as_list(doc.get("inputs")) if isinstance(i, dict)]
    return {
        "kind": "TaskDialog",
        "is": "action",
        "decoded": True,
        "display_name": doc.get("modelDisplayName"),
        "model_description": doc.get("modelDescription"),
        "action_kind": kind,
        "calls": "MCP server" if is_mcp else _ACTION_KIND_LABELS.get(kind, kind),
        "connection_reference": reference,
        "connector": connector_from_reference(reference),
        "operation": action.get("operationId") or details.get("operationId"),
        "flow_id": action.get("flowId"),
        # Invoker = the end user's own credentials. Maker = everyone acts with the maker's credentials.
        "credential_mode": get(action, "connectionProperties", "mode"),
        "confirmation": get(doc, "confirmation", "mode"),
        "inputs": [
            {"name": i.get("propertyName") or i.get("name"), "filled_by": i.get("kind"), "description": i.get("description")}
            for i in inputs
        ][:40],
        "outputs": [o.get("propertyName") for o in as_list(doc.get("outputs")) if isinstance(o, dict)][:40],
    }


def decode_instructions(doc: dict[str, Any]) -> dict[str, Any]:
    text = doc.get("instructions")
    text = text if isinstance(text, str) else ""
    caps = as_dict(doc.get("gptCapabilities"))
    starters = [s for s in as_list(doc.get("conversationStarters")) if isinstance(s, dict)]
    return {
        "kind": "GptComponentMetadata",
        "is": "instructions",
        "decoded": True,
        "display_name": doc.get("displayName"),
        "instructions": text,
        "instruction_chars": len(text),
        "conversation_starters": [{"title": s.get("title"), "text": s.get("text")} for s in starters][:20],
        "web_browsing": bool(caps.get("webBrowsing")),
        "code_interpreter": bool(caps.get("codeInterpreter")),
        "model": get(doc, "aISettings", "model", "modelNameHint") or get(doc, "aISettings", "model", "kind"),
    }


_KNOWLEDGE_LABELS = {
    "SharePointSearchSource": "SharePoint",
    "FederatedStructuredSearchSource": "structured data (Dataverse or connector)",
    "PublicSiteSearchSource": "public website",
    "BingCustomSearchSource": "Bing custom search",
    "DataverseStructuredSearchSource": "Dataverse",
    "AzureAISearchSource": "Azure AI Search",
    "GraphConnectorSearchSource": "Microsoft Graph connector",
    "OneDriveSearchSource": "OneDrive",
}


def decode_knowledge(doc: dict[str, Any]) -> dict[str, Any]:
    source = as_dict(doc.get("source"))
    kind = str(source.get("kind") or "Unknown")
    return {
        "kind": "KnowledgeSourceConfiguration",
        "is": "knowledge source",
        "decoded": True,
        "source_kind": kind,
        "source_type": _KNOWLEDGE_LABELS.get(kind, kind),
        "site": source.get("site") or source.get("url"),
        "credential_mode": get(source, "connectionProperties", "mode"),
        "skill_configuration": source.get("skillConfiguration"),
    }


_DECODERS = {
    "TaskDialog": decode_action,
    "GptComponentMetadata": decode_instructions,
    "KnowledgeSourceConfiguration": decode_knowledge,
}


def decode_component(row: dict[str, Any]) -> dict[str, Any]:
    """Decode one botcomponent row's data column. Never raises."""
    text = row.get("data")
    kind = yaml_kind(text)
    if row.get("componenttype") == 14 or (not text and row.get("filedata_name")):
        return {"kind": None, "is": "file", "decoded": True, "file_name": row.get("filedata_name") or row.get("name")}
    code = row.get("componenttype")
    if isinstance(code, int) and 0 <= code <= 8:
        # Classic (Power Virtual Agents) parts keep their definition in other columns, not as YAML.
        return {
            "kind": kind,
            "is": "classic component",
            "decoded": True,
            "note": "Classic component type; its definition is not YAML and is not decoded.",
        }
    if not text:
        return {"kind": None, "is": "empty", "decoded": False}
    doc = load_yaml(text)
    if not isinstance(doc, dict):
        return {"kind": kind, "is": "unparseable", "decoded": False}
    kind = str(doc.get("kind") or kind or "")
    try:
        if kind == "AdaptiveDialog":
            return decode_topic(doc, str(row.get("schemaname") or ""))
        if kind in _DECODERS:
            return _DECODERS[kind](doc)
    except Exception:  # an unexpected shape must never break an answer
        return {"kind": kind, "is": YAML_KINDS.get(kind, {}).get("is", "unknown"), "decoded": False}
    known = YAML_KINDS.get(kind)
    return {
        "kind": kind or None,
        "is": known["is"] if known else "unknown",
        "decoded": bool(known),
        "top_level_keys": sorted(map(str, doc.keys()))[:40],  # keys can be null or numbers
    }


def decode_bot_settings(row: dict[str, Any]) -> dict[str, Any]:
    """The switches hidden in bot.configuration, applicationmanifestinformation and synchronizationstatus."""

    def obj(column: str) -> dict[str, Any]:
        value = load_json(row.get(column))
        return value if isinstance(value, dict) else {}

    cfg, manifest, sync = obj("configuration"), obj("applicationmanifestinformation"), obj("synchronizationstatus")
    ai = as_dict(cfg.get("aISettings"))
    channels = []
    if isinstance(manifest.get("teams"), dict):
        channels.append("Teams")
    if get(manifest, "copilotChat", "isEnabled") or get(manifest, "microsoft365", "shareLink"):
        channels.append("Microsoft 365 Copilot")
    for channel in as_list(get(sync, "currentSynchronizationState", "channels")) or as_list(cfg.get("channels")):
        name = channel.get("channelId") or channel.get("id") or channel.get("$kind") if isinstance(channel, dict) else channel
        if name and str(name) not in channels:
            channels.append(str(name))
    return {
        "model_knowledge": ai.get("useModelKnowledge"),
        "file_analysis": ai.get("isFileAnalysisEnabled"),
        "semantic_search": ai.get("isSemanticSearchEnabled"),
        "content_moderation": ai.get("contentModeration"),
        "opt_in_latest_models": ai.get("optInUseLatestModels"),
        "generative_orchestration": get(cfg, "settings", "GenerativeActionsEnabled"),
        "recognizer": get(cfg, "recognizer", "$kind"),
        "connectable_by_other_agents": cfg.get("isAgentConnectable"),
        "web_search": get(cfg, "agentSettings", "web", "enableWebSearch"),
        "model_series": get(cfg, "agentSettings", "model", "series"),
        "channels": channels,
        "last_publish_status": get(sync, "lastFinishedPublishOperation", "status"),
        "last_publish_end": get(sync, "lastFinishedPublishOperation", "operationEnd"),
        "provisioning": get(sync, "currentSynchronizationState", "provisioningStatus"),
    }
