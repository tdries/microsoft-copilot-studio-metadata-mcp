# Changelog

## 0.1.0 (unreleased)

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
