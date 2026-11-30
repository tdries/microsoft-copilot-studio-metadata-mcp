# Contributing

Thanks for your interest. This is a small, focused MCP server, and contributions that keep it that way
are very welcome.

## Development setup

```bash
git clone https://github.com/tdries/microsoft-copilot-studio-metadata-mcp && cd microsoft-copilot-studio-metadata-mcp
uv sync --all-extras          # installs the package and the development tools
uv run pytest                 # tests run offline, no Dataverse needed
uv run ruff check .
uv run ruff format .
uv run mypy
```

Run the server from source against your own environment, or against an export file:

```bash
az login
export DATAVERSE_URL=https://yourorg.crm4.dynamics.com
uv run microsoft-copilot-studio-metadata-mcp
# or try it interactively:
npx @modelcontextprotocol/inspector uv run microsoft-copilot-studio-metadata-mcp
```

`scripts/list_requests.py` prints every GET the server would issue, without sending any.

## Guidelines

- **Read only.** GET requests only. Never add a tool or a client method that writes to Dataverse.
- **The model lives in one place.** Knowledge of tables, columns and coded values goes into `model.py`.
  A new table goes into `model.TABLES` first: `query` can only reach what is listed there.
- **Decoders never raise and never guess.** An unknown shape returns `decoded: False`.
- **Keep the tool surface small.** Every tool costs room in the context of the model. Prefer a better
  docstring or a new rule over a narrow new tool.
- **Standard library first.** The runtime dependencies are the MCP SDK and PyYAML. Keep it that way unless
  there is a strong reason.
- **Secrets through the environment only.** Never as tool arguments, never logged.
- **Nothing is written to stdout.** It carries the JSON-RPC protocol. Log to stderr.
- **No real data in the repository.** The test fixture in `tests/conftest.py` is invented. Never commit
  an export, a snapshot, an environment address, an organisation id or an agent name from a real tenant.
- Add or adjust a test for every change in behaviour, and update `CHANGELOG.md`.
- A renamed tool or a changed required argument is a **MAJOR** version change. Say so in the pull request.

## Reporting issues

Open an issue with your MCP client, the mode (live or snapshot), the way you sign in, and the exact tool
call with the `error` and `hint` it returned. For a decoding problem, add the output of `verify_model`.
Remove tokens, addresses and agent content first.
