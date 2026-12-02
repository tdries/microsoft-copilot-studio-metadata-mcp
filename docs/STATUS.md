# Status

Last updated: 2 December 2026. Version 0.1.0, alpha, released on GitHub as `v0.1.0` with signed files and an SBOM.
Repository: github.com/tdries/microsoft-copilot-studio-metadata-mcp. Not on PyPI.

## Works

* Fifteen tools, live mode and snapshot mode, nineteen governance rules.
* 96 tests pass without network, property tests included. Lint, format and strict type checks are clean.
* CI on three systems, CodeQL, fuzzing, OpenSSF Scorecard, Dependabot and a signed release workflow.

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

## Next, in order

1. Several environments in one server, with discovery of the default environment.
2. Sharing per agent from `principalobjectaccess`.
3. PyPI release. Decide the package name first: a name starting with `microsoft` may be refused there.
   Then set the repository variable `PUBLISH_TO_PYPI` to `true`; until then a tag only makes a GitHub release.
4. Usage and cost from the Power Platform and Agent 365 APIs, where the licence allows.
5. Foundry agents through the Foundry Agent Service API.

## Related

* The LinkedIn article "Beyond the Microsoft admin panels" is the launch story for this server.
* Open point from the live run: the article says one agent calls two flows; the live data shows three flow
  links across two agents.
