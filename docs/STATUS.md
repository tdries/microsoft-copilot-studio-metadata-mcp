# Status

Last updated: 2 December 2026. Version 0.1.1, alpha, on PyPI and in the MCP registry.
Repository: github.com/tdries/microsoft-copilot-studio-metadata-mcp.

## Works

* Fifteen tools, live mode and snapshot mode, nineteen governance rules.
* 96 tests pass without network, property tests included. Lint, format and strict type checks are clean.
* CI on three systems, CodeQL, fuzzing, OpenSSF Scorecard, Dependabot and a signed release workflow.

## Published

* GitHub, public, with signed releases `v0.1.0` and `v0.1.1` (Sigstore signatures and a CycloneDX SBOM).
* PyPI: `uvx microsoft-copilot-studio-metadata-mcp`. A version tag publishes there through Trusted Publishing.
* MCP registry: `io.github.tdries/microsoft-copilot-studio-metadata-mcp`, published by the release workflow.
* Glama lists the server. A pull request to the awesome MCP servers list is open (punkpeye/awesome-mcp-servers#21465).
* OpenSSF Best Practices passing badge, project 17391. OpenSSF Scorecard 7.7 on 2 December 2026.
* No open CodeQL or Dependabot alerts.

## Verified

* Offline: every tool against a real export of 21 agents and 322 components.
* Live, read only (27 November 2026): every request the server issues, some seventy GETs, sent to a real
  default environment from a signed in browser session. All answered as the client expects. Option sets
  and bot tables matched the model exactly.
* Live, Python client (1 December 2026): `tests/test_live.py` passed against the same environment, with the
  client signing in by itself through the Azure CLI. 21 agents and 334 components read, the model matched,
  nothing undecoded. A maker account gets 403 on `botcontentpack`; the server reports it as a warning.

## Not verified

* Sign in with an app registration (client secret) against a real environment. The Azure CLI path is verified.
  It needs an admin to add the app as an application user; a maker account cannot.
* The live run on 2 December 2026 showed every agent as state `Inactive` and status `Deprovisioned`. Check
  whether that is true in Copilot Studio or a decoding mistake.

## Next, in order

1. Several environments in one server, with discovery of the default environment.
2. Sharing per agent from `principalobjectaccess`.
3. Usage and cost from the Power Platform and Agent 365 APIs, where the licence allows.
4. Foundry agents through the Foundry Agent Service API.

## Related

* The LinkedIn article "Beyond the Microsoft admin panels" is the launch story for this server.
* Open point from the live run: the article says one agent calls two flows; the live data shows three flow
  links across two agents.
