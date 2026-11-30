"""The curated data model behind Microsoft Copilot Studio agents in Dataverse.

This file is the server's own knowledge of the model: which tables hold agent data, how they
relate, what the coded columns mean and which YAML kinds appear in ``botcomponent.data``.
``describe_model`` hands it to the assistant; ``verify_model`` checks it against a live
environment, because environments differ and Microsoft documents the tables, not the YAML.

Option set labels are kept here in English on purpose: Dataverse returns them in the language
of the calling user (a Dutch user gets "Kennisbron" for component type 16).
"""

from __future__ import annotations

from typing import Any

# ring: core = agent definition, link = many to many intersect, ref = what the links point to.
# entity_set is the Web API collection name. For link tables it is resolved from metadata at
# run time (None here), because intersect entity set names are not consistently documented.
TABLES: dict[str, dict[str, Any]] = {
    "bot": {
        "ring": "core",
        "entity_set": "bots",
        "key": "botid",
        "purpose": "One row per agent. Identity, owner, security switches and JSON settings.",
        "columns": {
            "name": "Display name of the agent",
            "schemaname": "Unique schema name. Every component's schemaname starts with it",
            "authenticationmode": "Who must sign in (option set, see OPTION_SETS)",
            "authenticationtrigger": "When sign in is asked: as needed or always",
            "accesscontrolpolicy": "Who may chat with the agent (option set)",
            "authorizedsecuritygroupids": "Entra group ids when access is by group membership",
            "configuration": "JSON. AI switches: model knowledge, file analysis, moderation, orchestration",
            "applicationmanifestinformation": "JSON. Teams and Microsoft 365 Copilot channel packaging",
            "synchronizationstatus": "JSON. Provisioning state, last publish operation and its result",
            "publishedon": "Last publish time. Empty means never published",
            "_ownerid_value": "Owner (user or team)",
            "createdon": "Created",
            "modifiedon": "Last modified",
            "language": "Primary language (LCID)",
            "template": "Template the agent was created from",
            "statecode": "Active or inactive",
            "statuscode": "Provisioning status",
            "ismanaged": "True when the agent arrived through a managed solution",
        },
    },
    "botcomponent": {
        "ring": "core",
        "entity_set": "botcomponents",
        "key": "botcomponentid",
        "purpose": "One row per part of an agent: topic, action, knowledge source, instructions, file. "
        "The definition is YAML in the data column.",
        "columns": {
            "name": "Display name of the part",
            "schemaname": "<agent schemaname>.<kind>.<name>, e.g. contoso_helpdesk.topic.Greeting",
            "componenttype": "What kind of part this row is (option set). The column to filter on",
            "data": "YAML definition. First line is 'kind: <YamlKind>' (see YAML_KINDS)",
            "description": "Maker's description. For actions this is what the orchestrator reads",
            "_parentbotid_value": "The agent this part belongs to",
            "_parentbotcomponentid_value": "Parent component, for nested parts",
            "_parentbotcomponentcollectionid_value": "Set when the part lives in a shared collection",
            "filedata_name": "File name for uploaded knowledge files (type 14)",
            "createdon": "Created",
            "modifiedon": "Last modified",
        },
    },
    "botcomponentcollection": {
        "ring": "core",
        "entity_set": "botcomponentcollections",
        "key": "botcomponentcollectionid",
        "purpose": "A set of components shared between agents.",
        "columns": {"name": "Name", "schemaname": "Schema name"},
    },
    "botcontentpack": {
        "ring": "core",
        "entity_set": "botcontentpacks",
        "key": "botcontentpackid",
        "purpose": "Packaged content. Present in live environments, absent from Microsoft's reference pages. "
        "Often not readable with a maker role.",
        "columns": {"name": "Name"},
    },
    "conversationtranscript": {
        "ring": "core",
        "entity_set": "conversationtranscripts",
        "key": "conversationtranscriptid",
        "purpose": "Conversations per agent. Personal data: off unless AGENT_INCLUDE_TRANSCRIPTS=1.",
        "columns": {
            "_bot_conversationtranscriptid_value": "The agent",
            "conversationstarttime": "Start",
            "content": "JSON activity log of the conversation",
            "createdon": "Created",
        },
        "sensitive": True,
    },
    # link tables (many to many)
    "bot_botcomponent": {"ring": "link", "links": ("bot", "botcomponent"), "purpose": "Agent uses a component it does not own"},
    "bot_botcomponentcollection": {
        "ring": "link",
        "links": ("bot", "botcomponentcollection"),
        "purpose": "Agent uses a shared collection",
    },
    "bot_botcontentpack": {"ring": "link", "links": ("bot", "botcontentpack"), "purpose": "Agent uses a content pack"},
    "bot_environmentvariabledefinition": {
        "ring": "link",
        "links": ("bot", "environmentvariabledefinition"),
        "purpose": "Agent uses an environment variable",
    },
    "botcomponent_botcomponent": {
        "ring": "link",
        "links": ("botcomponent", "botcomponent"),
        "purpose": "Component depends on another component",
    },
    "botcomponent_workflow": {"ring": "link", "links": ("botcomponent", "workflow"), "purpose": "Component calls a cloud flow"},
    "botcomponent_connectionreference": {
        "ring": "link",
        "links": ("botcomponent", "connectionreference"),
        "purpose": "Component uses a connection",
    },
    "botcomponent_environmentvariabledefinition": {
        "ring": "link",
        "links": ("botcomponent", "environmentvariabledefinition"),
        "purpose": "Component uses an environment variable",
    },
    "botcomponent_aipluginoperation": {
        "ring": "link",
        "links": ("botcomponent", "aipluginoperation"),
        "purpose": "Component uses an AI plugin operation",
    },
    "botcomponent_dvtablesearch": {
        "ring": "link",
        "links": ("botcomponent", "dvtablesearch"),
        "purpose": "Knowledge source searches Dataverse tables",
    },
    "botcomponent_msdyn_aimodel": {
        "ring": "link",
        "links": ("botcomponent", "msdyn_aimodel"),
        "purpose": "Component uses an AI Builder model or prompt",
    },
    # referenced tables: read only the columns that name the thing, never business data
    "connectionreference": {
        "ring": "ref",
        "entity_set": "connectionreferences",
        "key": "connectionreferenceid",
        "purpose": "A named pointer to a connection. connectorid tells which connector it is.",
        "columns": {
            "connectionreferencelogicalname": "Logical name",
            "connectionreferencedisplayname": "Display name",
            "connectorid": "e.g. /providers/Microsoft.PowerApps/apis/shared_office365",
            "_ownerid_value": "Owner",
        },
    },
    "workflow": {
        "ring": "ref",
        "entity_set": "workflows",
        "key": "workflowid",
        "purpose": "Cloud flows (category 5). Only name, state and owner are read.",
        "columns": {
            "name": "Flow name",
            "category": "5 = modern flow",
            "statecode": "0 draft, 1 activated",
            "_ownerid_value": "Owner",
        },
    },
    "environmentvariabledefinition": {
        "ring": "ref",
        "entity_set": "environmentvariabledefinitions",
        "key": "environmentvariabledefinitionid",
        "purpose": "Environment variables agents read.",
        "columns": {"schemaname": "Schema name", "displayname": "Display name", "type": "Type"},
    },
    "aipluginoperation": {
        "ring": "ref",
        "entity_set": "aipluginoperations",
        "key": "aipluginoperationid",
        "purpose": "Operations of AI plugins.",
        "columns": {"name": "Name"},
    },
    "dvtablesearch": {
        "ring": "ref",
        "entity_set": "dvtablesearchs",
        "key": "dvtablesearchid",
        "purpose": "A Dataverse search configuration used as knowledge.",
        "columns": {"name": "Name", "searchtype": "Search type"},
    },
    "msdyn_aimodel": {
        "ring": "ref",
        "entity_set": "msdyn_aimodels",
        "key": "msdyn_aimodelid",
        "purpose": "AI Builder models and prompts.",
        "columns": {"msdyn_name": "Name"},
    },
    "systemuser": {
        "ring": "ref",
        "entity_set": "systemusers",
        "key": "systemuserid",
        "purpose": "Owners. Used to spot agents whose owner is disabled.",
        "columns": {"fullname": "Name", "internalemailaddress": "Email", "isdisabled": "True when the account is disabled"},
    },
    "team": {"ring": "ref", "entity_set": "teams", "key": "teamid", "purpose": "Owning teams.", "columns": {"name": "Name"}},
}

RELATIONSHIPS = [
    "botcomponent._parentbotid_value -> bot.botid (which agent a part belongs to)",
    "botcomponent._parentbotcomponentid_value -> botcomponent.botcomponentid (nested parts)",
    "botcomponent._parentbotcomponentcollectionid_value -> botcomponentcollection (shared parts)",
    "conversationtranscript._bot_conversationtranscriptid_value -> bot.botid",
    "bot._ownerid_value / botcomponent._ownerid_value -> systemuser.systemuserid or team.teamid",
    "link tables hold two id columns, one per side, e.g. botcomponent_workflow(botcomponentid, workflowid)",
    "naming: botcomponent.schemaname starts with bot.schemaname + '.'",
]

OPTION_SETS: dict[str, dict[int, str]] = {
    "botcomponent.componenttype": {
        0: "Topic (classic)",
        1: "Skill (classic)",
        2: "Variable (classic)",
        3: "Entity (classic)",
        4: "Dialog (classic)",
        5: "Trigger (classic)",
        6: "Language understanding",
        7: "Language generation",
        8: "Dialog schema",
        9: "Topic",
        10: "Translations",
        11: "Entity",
        12: "Variable",
        13: "Skill",
        14: "File attachment",
        15: "Instructions (custom GPT)",
        16: "Knowledge source",
        17: "External trigger",
        18: "Agent settings",
        19: "Test case",
        20: "Custom metric",
    },
    "bot.authenticationmode": {
        0: "Unspecified",
        1: "None",
        2: "Integrated (Microsoft Entra ID)",
        3: "Custom Microsoft Entra ID",
        4: "Generic OAuth2",
    },
    "bot.authenticationtrigger": {0: "As needed", 1: "Always"},
    "bot.accesscontrolpolicy": {0: "Any user", 1: "Agent readers (shared users)", 2: "Group membership", 3: "Any (multi tenant)"},
    "bot.statecode": {0: "Active", 1: "Inactive"},
    "bot.statuscode": {1: "Provisioned", 2: "Deprovisioned", 3: "Provisioning", 4: "Provision failed", 5: "Missing licence"},
}

# componenttype 9 holds both topics and actions; the YAML kind tells them apart.
YAML_KINDS: dict[str, dict[str, str]] = {
    "AdaptiveDialog": {
        "componenttype": "9",
        "is": "topic",
        "read": "beginDialog.kind is the trigger; beginDialog.intent.triggerQueries are trigger phrases; "
        "beginDialog.actions is the step tree (also under elseActions and conditions[].actions)",
    },
    "TaskDialog": {
        "componenttype": "9",
        "is": "action (tool)",
        "read": "action.kind says what is called (connector, flow, MCP server, another agent); "
        "action.connectionReference names the connection; action.connectionProperties.mode is "
        "Invoker (end user's credentials) or Maker (the maker's own credentials)",
    },
    "GptComponentMetadata": {
        "componenttype": "15",
        "is": "instructions",
        "read": "instructions is the system prompt; conversationStarters; gptCapabilities "
        "(webBrowsing, codeInterpreter); aISettings.model",
    },
    "KnowledgeSourceConfiguration": {
        "componenttype": "16",
        "is": "knowledge source",
        "read": "source.kind is the type; source.site is the SharePoint or web address. "
        "Only a pointer: the documents are not in Dataverse",
    },
    "DefaultFeedbackCollection": {"componenttype": "18", "is": "agent setting", "read": "feedback collection switch"},
}

# beginDialog.kind values that mark a system topic (fired by the platform, not by a user phrase).
SYSTEM_TRIGGERS = {
    "OnConversationStart",
    "OnError",
    "OnEscalate",
    "OnSignIn",
    "OnUnknownIntent",
    "OnSystemRedirect",
    "OnSelectIntent",
    "OnInactivity",
    "OnRedirect",
    "OnPlanComplete",
    "OnKnowledgeRequested",
    "OnGeneratedResponse",
    "OnActivity",
    "OnEventActivity",
    "OnMessageActivity",
    "OnOutgoingMessage",
}
# Topics every new agent gets from the template (schemaname suffix after '.topic.').
TEMPLATE_TOPICS = {
    "Greeting",
    "Goodbye",
    "ThankYou",
    "StartOver",
    "Escalate",
    "Fallback",
    "ConversationStart",
    "EndofConversation",
    "MultipleTopicsMatched",
    "OnError",
    "ResetConversation",
    "Search",
    "Signin",
    "Lesson1",
    "Lesson2",
    "Lesson3",
}

NOT_IN_THESE_TABLES = [
    "Usage numbers, sessions and Copilot credit consumption (Agent 365 and Power Platform admin center)",
    "Licences and cost (Microsoft 365 admin center, Agent 365 cost management)",
    "The documents behind a knowledge source (they stay in SharePoint; only the pointer is stored)",
    "The agent's Entra identity and Graph permissions (Entra, Agent 365 registry)",
    "Who an agent is shared with at user level (principalobjectaccess; not read by this server yet)",
    "Agents built outside Copilot Studio: Agent Builder, SharePoint agents, Foundry",
    "Change history. Take snapshots with save_snapshot and compare with diff_snapshot",
]

# Question -> how to answer. The assistant reads these before it writes its own query.
RECIPES: dict[str, list[str]] = {
    "inventory": [
        "How many agents, by owner / language / template? -> list_agents, or aggregate(table='bot', by=...)",
        "Which agents were never published? -> list_agents(published=False)",
        "What did one agent get built with? -> get_agent(agent)",
    ],
    "security": [
        "Agents without sign in, or open to any user? -> inventory_health(category='security')",
        "Which actions run on the maker's own credentials? -> find_agents_using('Maker', kind='credential_mode')",
        "Which agents may answer from general model knowledge or the web? -> list_agents, columns model_knowledge / web_browsing",
        "Which topics make raw HTTP calls? -> find_agents_using('HttpRequestAction', kind='topic_step')",
    ],
    "knowledge and data": [
        "Which SharePoint sites feed which agents? -> find_agents_using('sharepoint', kind='knowledge_site')",
        "Which agents share one knowledge source? -> find_agents_using('<site or name>')",
        "Which agents carry uploaded files? -> query(table='botcomponent', filter='componenttype eq 14')",
    ],
    "tools and connections": [
        "Which connectors are in use, by how many agents? -> find_agents_using('', kind='connector')",
        "What breaks if this connection or flow goes away? -> find_agents_using('<name or id>')",
        "Which agents use MCP servers or call other agents? -> find_agents_using('', kind='action_kind')",
    ],
    "logic": [
        "What is the agent told to do? -> get_agent(agent) gives instructions; search('<phrase>') finds text across agents",
        "Which topics are custom, which come from the template? -> get_agent(agent, detail='full'), topic origin",
        "Which trigger phrases exist? -> get_component(<topic id>)",
    ],
    "hygiene and lifecycle": [
        "Default names, missing descriptions, stale agents, duplicates -> inventory_health()",
        "Unpublished changes -> inventory_health(category='lifecycle')",
        "Near copies -> compare_agents(a, b)",
    ],
    "change over time": [
        "What changed since last week? -> save_snapshot() on a schedule, then diff_snapshot(<older file>)",
    ],
}


def describe() -> dict[str, Any]:
    """The whole model as one JSON friendly structure."""
    return {
        "tables": {
            name: {k: v for k, v in spec.items() if k in ("ring", "purpose", "key", "columns", "links", "sensitive")}
            for name, spec in TABLES.items()
        },
        "relationships": RELATIONSHIPS,
        "option_sets": {k: {str(i): label for i, label in v.items()} for k, v in OPTION_SETS.items()},
        "yaml_kinds": YAML_KINDS,
        "recipes": RECIPES,
        "not_in_these_tables": NOT_IN_THESE_TABLES,
        "notes": [
            "Labels returned by Dataverse are in the caller's language; the option sets here are the stable English reading.",
            "componenttype 9 holds topics (AdaptiveDialog) and actions (TaskDialog): use the YAML kind.",
            "The YAML inside botcomponent.data is undocumented and can change. Unknown kinds are returned raw.",
        ],
    }


def label(option_set: str, value: Any) -> str | None:
    try:
        return OPTION_SETS[option_set].get(int(value))
    except (KeyError, TypeError, ValueError):
        return None
