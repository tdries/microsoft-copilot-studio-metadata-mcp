# TD MCP Copilot Studio

Project of Tim Dries. An MCP server that lets an AI assistant answer any analytical question
about Microsoft Copilot Studio agents, by reading the Dataverse tables behind them. Read only.
Package name: `microsoft-copilot-studio-metadata-mcp`. Modelled on the Tableau Knowledge MCP server.

Read these before you change anything:

* `docs/STATUS.md`: what works, what is verified, what is next. Keep it current.
* `docs/CONTEXT.md`: how the project came to be, what Tim asked for and the gap against that ask.
* `docs/DECISIONS.md`: the design decisions and why. Log new ones there.
* `scripts/list_requests.py`: prints every GET the server issues, without sending any
* `scripts/check_snapshot.py`: runs every tool on a snapshot and prints counts only.
* `docs/YAML-SHAPES.md`: every key and enumerated value seen in real `botcomponent.data`.
* `docs/LIVE-CHECK.md`: how the read only check against a real environment was done, and its results.
* `docs/MICROSOFT-LANDSCAPE.md`: what Microsoft already offers, with sources.
* `.local/PRIVATE-CONTEXT.md`: environment addresses, file locations, the article. Not in version control.

Real data for testing sits in `.local/real-export.json` (not in version control). Run
`AGENT_SNAPSHOT_FILE=.local/real-export.json uv run python scripts/check_snapshot.py` after changing a
decoder or a rule. It prints counts only. Never copy names, instructions or addresses from that file into
the repo, a commit message, a test or an answer meant for publication.

## Rules

* The server is read only. Never add a tool or client method that writes to Dataverse.
* `model.py` is the single place for knowledge of the data model. Tools read it; do not hard code table or
  option knowledge elsewhere.
* Decoders in `decode.py` never raise and never guess. An unknown shape returns `decoded: False`.
* Every tool answer is JSON text, capped in size, with an `error` and a `hint` on failure.
* New tables go into `model.TABLES` first. `query` can only reach what is listed there.
* The test fixture in `tests/conftest.py` is invented. Never commit a real export or snapshot, and never put
  tenant names, environment addresses, organisation ids or client project names in the repo.
* No secrets in the repo. Credentials come from the environment.
* Tim's preference for prose written for him or for publication: no hyphens or dashes.
* Before a commit: `uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run mypy`.
* The tool names and arguments are the public API, pinned in `tests/tool_contract.json`. Change it on purpose
  only, and note it in the changelog.
* The repository is public. Scan for tenant details and secrets before every push.

## Layout

* `src/microsoft_copilot_studio_metadata_mcp/model.py`: the curated data model
* `.../decode.py`: YAML and JSON decoders
* `.../client.py`: live Dataverse client (GET only) and snapshot source
* `.../odata.py`: the safe query subset, validated and evaluated locally
* `.../inventory.py`: decoded inventory, dependency index, health rules, compare, diff
* `.../server.py`: the fifteen MCP tools
* `scripts/list_requests.py`: prints every GET the server issues, without sending any
* `scripts/check_snapshot.py`: runs every tool on a snapshot and prints counts only
* `tests/test_properties.py` and `fuzz/`: property tests and the fuzzer for untrusted input
* `.github/workflows/`: CI on three systems, CodeQL, fuzzing, OpenSSF Scorecard, signed release
