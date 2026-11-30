# Context: how this project came to be

This file carries over what was worked out in the chat sessions of 27 and 30 November 2026, before the
project moved here. Read it once. `STATUS.md` says where things stand, `DECISIONS.md` why.
Private details (environment addresses, file locations) are in `.local/PRIVATE-CONTEXT.md`, which is not
in version control.

## The path that led here

1. A question about where Copilot Studio agent data lives led to a diagram of the `bot` and
   `botcomponent` tables in Dataverse, verified against a live environment.
2. The agents of one maker (21 agents, 322 components) were exported through the Dataverse Web API,
   one file per table.
3. That became a LinkedIn article, "Beyond the Microsoft admin panels: get your hands on your agent
   data". Its argument: use Agent 365 for breadth and control, use the data model for depth.
4. The article raised the product idea: an MCP server that carries the model knowledge, so an assistant
   can answer the questions instead of a consultant writing queries. This project.

## What Tim asked for, in his words

* An MCP server for Microsoft Copilot metadata, "in full analogy of" the Tableau Knowledge MCP server
* "the mcp can answer any analytical question: (permission, cost, functional, logical, ... about all the
  microsoft agents)"
* "the mcp server, needs to be able to query all the agent related table, and needs to perfectly now the
  model behind it"
* "think about all the things somebody would like to know aout it's agents, then start building"
* "it needs to be a world class mcp server"
* "test it against my real enviroment, read only"

How those were translated:

| Ask | Where it landed |
|---|---|
| Analogy with the Tableau server | Same shape: local, stdio, two dependencies, condensed answers, errors with a next step, same repo layout |
| Any analytical question | `query` and `aggregate` as the open surface, decoded tools for the common questions, `docs/QUESTIONS.md` as the catalogue |
| All agent related tables | Fixed allow list in `model.TABLES`: 5 core, 11 link, 8 referenced |
| Perfectly know the model | Curated model, `verify_model` against the environment, defensive decoders. Exact for tables and option sets; best effort for the undocumented YAML |
| Permission, cost, all Microsoft agents | Only partly: see the gap below |
| World class | Not there yet: see `STATUS.md` for the list |

## The honest gap against the ask

The ask covers permission, cost and all Microsoft agents. Version 0.1 covers Copilot Studio definitions in
one environment. What is missing, and where it would come from:

| Missing | Source | Note |
|---|---|---|
| Cost, credits, usage | Agent 365 cost management, Power Platform admin APIs | Licence dependent |
| Permissions beyond the agent's own settings | Entra agent identities, Agent 365 registry, `principalobjectaccess` | The registry Graph API needs Agent 365 or E7 |
| Agent Builder and SharePoint agents | Agent 365 registry, Microsoft 365 package APIs | Much thinner than Copilot Studio |
| Foundry agents | Foundry Agent Service API | Definitions and versions are available through a documented API |
| Several environments | Power Platform environments API | Makers mostly build in the default environment |

A design idea that was discussed and not built: two layers. A small agent metadata model (agent, component,
dependency, permission, usage and cost, snapshot date) filled by collectors per source, and the MCP server
on top. The snapshot files are the first step in that direction, and the same model could feed Power BI.

## Why a specific server and not the generic Dataverse MCP

* The generic one returns raw rows: a `componenttype` number and a YAML blob. No decoding, no joins.
* It can read business data and it can write. This one cannot do either.
* Its tools are charged when called from agents built outside Copilot Studio (since 15 December 2025).
* Labels come back in the caller's language. A Dutch account gets "Kennisbron" for component type 16.

## What the real data taught

From the export and the live check on a default environment:

* Agents live per environment, and makers build in the default one. The first environment we looked at
  held zero agents.
* A maker account sees its own agents only. `botcontentpack` and `conversationtranscript` are refused.
* 322 components were 262 topics, 17 actions, 24 knowledge sources, 17 instruction sets, 1 file, 1 setting.
  Only 2 of the 262 topics were custom: the rest ship with every new agent.
* Component type 9 holds both topics (`AdaptiveDialog`) and actions (`TaskDialog`). Only the YAML kind
  tells them apart.
* 8 of 17 actions were MCP servers (`InvokeExternalAgentTaskAction` with `ModelContextProtocolMetadata`).
* 4 actions ran on the maker's own credentials for every user (`connectionProperties.mode: Maker`). This is
  the strongest security finding and the reason for the `maker_credentials` rule.
* `$expand` hides links to rows the caller cannot read. The intersect entity sets do not. One flow link was
  only visible that way.
* The live environment held 12 classic components (types 0 to 8) with no agent and no YAML.
* All 21 component type values and the three other option sets matched the model.
* Status code 2 (deprovisioned) was set on every agent, published ones included, so it is not a finding.

`docs/YAML-SHAPES.md` lists every key and enumerated value seen. `docs/LIVE-CHECK.md` describes the check.

## Naming

* Project folder: TD MCP Copilot Studio.
* Package and repo: `microsoft-copilot-studio-metadata-mcp`. "Microsoft Copilot" alone was avoided
  because it suggests Microsoft 365 Copilot, which this does not touch.
* The tables still say "bot", a leftover from Power Virtual Agents.

## Working agreements

* Tim's standing preference for anything written for him or published: no hyphens or dashes in prose.
* Nothing that identifies the tenant, the environment or client projects goes into the repo or into
  anything public.
* Read only towards any customer environment, always.
