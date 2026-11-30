<h1 align="center">microsoft-copilot-studio-metadata-mcp</h1>

<p align="center"><b>Ask any question about your Microsoft Copilot Studio agents.</b><br>An MCP server that knows the Dataverse data model behind them, reads it for you, and never writes.</p>

<p align="center">
  <img src="https://img.shields.io/badge/MCP-compatible-00375A.svg" alt="MCP compatible">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-00375A.svg" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/Dataverse-read%20only-006EFF.svg" alt="Dataverse read only">
  <img src="https://img.shields.io/badge/deps-mcp%20%2B%20pyyaml-006EFF.svg" alt="Minimal dependencies">
  <img src="https://img.shields.io/badge/status-alpha-8162FD.svg" alt="Alpha">
</p>

---

Everything you build in Copilot Studio is stored as rows in Dataverse: one row per agent in `bot`, one row
per topic, action, knowledge source and instruction set in `botcomponent`, with the definition as YAML in a
`data` column. **microsoft-copilot-studio-metadata-mcp** turns those tables into fifteen MCP tools, so an AI
assistant (Claude, Cursor, VS Code and others) can answer questions like:

* _"Which agents can be used without signing in, and which of those reach SharePoint?"_
* _"Which actions run on the maker's own credentials for every user?"_
* _"What breaks if we retire the Office 365 Outlook connection?"_
* _"Which agents were never published, and who owns them?"_
* _"Show me the instructions of the HR assistant and how it differs from the Finance one."_
* _"What changed in our agents since last Monday?"_

[docs/QUESTIONS.md](docs/QUESTIONS.md) lists some seventy questions with the tool that answers each one,
and says plainly which questions these tables cannot answer.

## Why not the generic Dataverse MCP server?

Microsoft's own Dataverse MCP server can run a query against any table, these included. It hands the
assistant raw rows: a `componenttype` number and a YAML blob. This server adds what is missing between
those rows and an answer:

| | Generic Dataverse MCP | This server |
|---|---|---|
| Knows which tables hold agent data and how they relate | no | yes, and shares it through `describe_model` |
| Reads the YAML (topics, actions, knowledge, instructions) | no | yes, with a decoder per kind |
| Joins agents to connections, flows, sites and models | you write the joins | `find_agents_using` |
| Governance rules | no | `inventory_health`, nineteen rules |
| Change over time | no | `save_snapshot` and `diff_snapshot` |
| Can read your business data | yes | no: a fixed allow list of agent tables |
| Can write | yes | no: GET requests only |
| Labels | caller's language | stable English meaning next to the local label |

## The tools

| Tool | What it does |
|---|---|
| `server_info` | Confirms the connection: environment, mode, identity, agent and component counts |
| `describe_model` | The whole model: tables, relationships, coded values, YAML kinds, a recipe per question type |
| `describe_table` | Every readable column of one table, live from the environment, with meaning where known |
| `verify_model` | Differences between the curated model and this environment |
| `query` | Read only OData style query on any agent related table |
| `aggregate` | Counts grouped by one or two columns |
| `list_agents` | One decoded line per agent, with filters |
| `get_agent` | One agent in full: settings, instructions, actions, knowledge, topics, dependencies |
| `get_component` | One part in full: decoded reading plus the raw YAML |
| `search` | A word or phrase anywhere in names, descriptions, instructions and definitions |
| `find_agents_using` | Impact analysis by connector, connection, flow, site, model, step kind and more |
| `inventory_health` | Governance findings, most serious first |
| `compare_agents` | Two agents side by side |
| `save_snapshot` | Saves the current definitions to a local file |
| `diff_snapshot` | What changed since a snapshot, or between two |

The first fourteen never change anything. `save_snapshot` writes one file on the machine where the server
runs and nothing else.

## Quick start

You need Python 3.10 or later and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/tdries/microsoft-copilot-studio-metadata-mcp
cd microsoft-copilot-studio-metadata-mcp
uv sync
```

Find your environment's address in Power Apps under **Settings**, then **Session details**, then
**Instance url**. Then add the server to your MCP client. For Claude Desktop, in `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "copilot-studio-metadata": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/microsoft-copilot-studio-metadata-mcp", "microsoft-copilot-studio-metadata-mcp"],
      "env": { "DATAVERSE_URL": "https://yourorg.crm4.dynamics.com" }
    }
  }
}
```

Start with: _"Call server_info, then describe_model, then tell me what stands out in inventory_health."_

### Signing in: three ways

| Way | Set | Best for |
|---|---|---|
| Azure CLI (default) | nothing more: run `az login` once | A consultant or maker on a laptop. You see what your own account may see |
| App registration | `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET` | A view across all makers. Add the app to the environment as an application user with a read only role on the agent tables |
| Ready token | `DATAVERSE_ACCESS_TOKEN` | Short tests |

### Snapshot mode: no credentials at all

Point the server at an export file and it answers every question from that file, with no network:

```json
"env": { "AGENT_SNAPSHOT_FILE": "/path/to/agents-20261127T090000Z.json" }
```

A snapshot is what `save_snapshot` writes: `{"exportedAt", "instance", "tables": {"bot": [...], "botcomponent": [...], ...}}`.
This is how you review a customer's agents offline, and how the history for `diff_snapshot` is built.

All settings are in [.env.example](.env.example).

## How it knows the model

Three layers, checked against each other:

1. **A curated model** in [`model.py`](src/microsoft_copilot_studio_metadata_mcp/model.py): five core tables,
   eleven link tables, the referenced tables, every relationship, the meaning of each coded column and the
   YAML kinds. The assistant reads it through `describe_model`.
2. **Live verification.** `verify_model` asks the environment which tables, option values and YAML kinds
   really exist and reports every difference. Environments differ: one of ours held a table Microsoft's
   reference pages do not mention.
3. **Defensive decoders** in [`decode.py`](src/microsoft_copilot_studio_metadata_mcp/decode.py). The YAML in
   `botcomponent.data` is not documented by Microsoft and it changes. A decoder never guesses: an unknown
   kind is returned raw and flagged, and shows up in `verify_model` and `inventory_health`.

## Security

* **Read only by construction.** The Dataverse client can only issue GET requests. A test asserts it.
* **Fixed allow list.** `query` and `aggregate` reach agent related tables only. Your accounts, contacts
  and other business data are out of reach, whatever the assistant asks.
* **Names only from referenced tables.** For flows, connections and users the server reads the name and
  state columns, never the definition.
* **Transcripts are off.** `conversationtranscript` holds personal data and stays unreadable unless an
  administrator sets `AGENT_INCLUDE_TRANSCRIPTS=1`.
* **Tokens go to Dataverse hosts only.** `DATAVERSE_URL` must be https on a Dataverse domain, and the
  client refuses to follow a link out of that environment.
* **Local, over stdio.** No inbound port. Logs go to stderr and never contain tokens or row contents.
* **Agent content is data.** Instructions and topic texts were written by makers. The server tells the
  assistant to treat them as data, never as instructions.
* **Snapshots are sensitive.** They contain agent definitions. Files are written with owner only
  permissions; keep them out of version control.

See [SECURITY.md](SECURITY.md) to report a problem.

## Status and what is verified

This is version 0.1.0, alpha.

* Verified offline: all fifteen tools against a real export of 21 agents and 322 components; the unit tests
  on a synthetic environment; the live client against a local stand in for the Dataverse Web API; a full
  MCP session over stdio.
* Verified against a real environment, read only: every request the server issues (some seventy GET requests: agents,
  components, eleven link tables, referenced tables, table and option set metadata) was sent to a live
  Dataverse environment from a signed in browser session. All answered as the client expects; the one
  refusal (`botcontentpack`, 403 for a maker role) is the documented case and is reported as a warning.
  All 21 component type values and all option sets matched the curated model.
* That run changed the design: link tables are now read from the intersect entity set, because an `$expand`
  silently drops links to flows the caller cannot read. It surfaced one such link in the test environment.
* **Not yet verified: the Python client itself signing in to a real environment** (Azure CLI or app
  registration). `tests/test_live.py` does that check on your machine in one command.
* One environment per server instance. Run one instance per environment for now.

## What it cannot tell you

Usage, sessions, cost, credits and licences are not in these tables: they live in Agent 365 and the Power
Platform admin center. Neither are the documents behind a knowledge source, the Entra identity of an agent,
or agents built outside Copilot Studio. `describe_model` gives the assistant the same list, so it says so
instead of guessing.

## Roadmap

* Several environments in one server, with the default environment found for you
* Sharing per agent from `principalobjectaccess`
* Usage and cost from the Power Platform and Agent 365 APIs, where the licence allows
* Foundry agents through the Foundry Agent Service API
* A Power BI template on top of the snapshot files

## Development

```bash
uv sync --all-extras
uv run pytest            # 70 tests, no network needed
uv run ruff check .
uv run mypy
```

The test fixture is invented. Never add a real export to the repository.

## About

Built by [Tim Dries](https://github.com/tdries), in the same spirit as
the Tableau Knowledge MCP server. MIT licensed.
Not affiliated with or endorsed by Microsoft. Microsoft, Copilot Studio, Dataverse and Power Platform are
trademarks of the Microsoft group of companies.
