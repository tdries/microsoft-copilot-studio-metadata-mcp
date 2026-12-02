# Changelog

## Unreleased

* README: support section with a Ko-fi link, and badges for PyPI, Glama, OpenSSF Best Practices and the MCP registry.
* `.github/FUNDING.yml`, so the repository shows a Sponsor button.

## 0.1.1 (2 December 2026)

* First release on PyPI: the server starts with `uvx microsoft-copilot-studio-metadata-mcp`, no clone needed.
* CI runs macOS on Python 3.10 and 3.13 only, because macOS runners are scarce. Linux and Windows still
  cover 3.10 to 3.13.
* GitHub Actions updated to their current releases.
* Release workflow: after a PyPI upload, the version is also published to the MCP registry.

## 0.1.0 (2 December 2026)

First version.

* Fifteen tools: `server_info`, `describe_model`, `describe_table`, `verify_model`, `query`, `aggregate`,
  `list_agents`, `get_agent`, `get_component`, `search`, `find_agents_using`, `inventory_health`,
  `compare_agents`, `save_snapshot`, `diff_snapshot`.
* Curated model of the agent tables, with English meanings for coded columns.
* Decoders for topics, actions, instructions, knowledge sources and agent settings.
* Live mode (Dataverse Web API, GET only) and snapshot mode (export file, no network).
* Nineteen governance rules.
* Link tables are read from the intersect entity sets, so links to rows the caller cannot read are kept
  and reported as `unresolved_dependency`.
* Classic (Power Virtual Agents) component types are named, not guessed.
* Redirects are never followed, so a token cannot be carried to another host.
* Hardening found by property tests and the fuzzer:
  * YAML with an impossible date, very deep nesting or keys that are not text no longer breaks a decoder.
  * `DATAVERSE_URL` must be a plain `https://host`. An address with a user name, a blank or a broken
    IPv6 part is refused as a configuration error.
* Every tool has a human title next to its annotations.
* The tool names and arguments are pinned in `tests/tool_contract.json`.
* Property tests (Hypothesis) and a fuzzer (atheris) for filters, agent YAML and the environment address.
* CI on Linux, Windows and macOS for Python 3.10 to 3.13, CodeQL, OpenSSF Scorecard, Dependabot with a
  7 day cooldown, GitHub Actions pinned by commit SHA.
* Release workflow: every GitHub release carries Sigstore signatures and a CycloneDX SBOM. The PyPI upload
  through Trusted Publishing stays off until the repository variable `PUBLISH_TO_PYPI` is set to `true`.
* `server.json` for the MCP registry.
* Security policy, contributing guide, code of conduct, support guide, issue and pull request templates.
* README in the layout of the Tableau GraphQL server: banner, badges, example questions per theme, architecture
  diagram and three demo GIFs rendered from invented data.
