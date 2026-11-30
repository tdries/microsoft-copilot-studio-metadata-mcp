# Status

Last updated: 30 November 2026. Version 0.1.0, alpha. Repository: github.com/tdries/microsoft-copilot-studio-metadata-mcp. Not on PyPI.

## Works

* Fifteen tools, live mode and snapshot mode, nineteen governance rules.
* 96 tests pass without network, property tests included. Lint, format and strict type checks are clean.
* CI on three systems, CodeQL, fuzzing, OpenSSF Scorecard, Dependabot and a signed release workflow.

## Verified

* Offline: every tool against a real export of 21 agents and 322 components.
* Live, read only (27 November 2026): every request the server issues, some seventy GETs, sent to a real
  default environment from a signed in browser session. All answered as the client expects. Option sets
  and bot tables matched the model exactly.

## Not verified

* The Python client signing in by itself (Azure CLI or app registration) against a real environment.
  Run: `DATAVERSE_LIVE=1 DATAVERSE_URL=https://<org>.crm4.dynamics.com uv run pytest tests/test_live.py -s`

## Next, in order

1. Run the live test above and fix what it surfaces.
2. Several environments in one server, with discovery of the default environment.
3. Sharing per agent from `principalobjectaccess`.
4. PyPI release. Decide the package name first: a name starting with `microsoft` may be refused there.
5. Usage and cost from the Power Platform and Agent 365 APIs, where the licence allows.
6. Foundry agents through the Foundry Agent Service API.

## Related

* The LinkedIn article "Beyond the Microsoft admin panels" is the launch story for this server.
* Open point from the live run: the article says one agent calls two flows; the live data shows three flow
  links across two agents.
