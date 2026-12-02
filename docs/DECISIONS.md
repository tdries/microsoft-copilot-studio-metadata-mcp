# Decisions

| Date | Decision | Why |
|---|---|---|
| 27 Nov 2026 | Build a specific server instead of relying on the generic Dataverse MCP | The generic one returns raw rows and YAML, can read business data and can write. The value is the decoding and the model knowledge |
| 27 Nov 2026 | Read only, GET requests only, fixed allow list of tables | Safe to point at a customer environment. Enforced in code and asserted in tests |
| 27 Nov 2026 | Curated model in one file, checked live by `verify_model` | Environments differ and Microsoft documents the tables, not the YAML |
| 27 Nov 2026 | Decoders never guess; unknown kinds are returned raw and flagged | The YAML in `botcomponent.data` is undocumented and changes |
| 27 Nov 2026 | English meanings for coded values kept in the model | Dataverse returns labels in the caller's language |
| 27 Nov 2026 | Two modes: live and snapshot | Snapshot mode allows offline review and gives history for diffs |
| 27 Nov 2026 | Transcripts off by default | Personal data; most roles cannot read them anyway |
| 27 Nov 2026 | Link tables read from the intersect entity sets, `$expand` only as fallback | Found in the live run: `$expand` drops links to rows the caller cannot read |
| 27 Nov 2026 | Classic component types 0 to 8 are named, not decoded | They hold no YAML and belong to no agent in the tested environment |
| 27 Nov 2026 | Dependencies limited to the MCP SDK and PyYAML; HTTP through the standard library | Same footprint as the Tableau server; easy to audit |
| 27 Nov 2026 | One environment per server instance in version 0.1 | Keeps sign in simple. Several environments is the next step |
| 30 Nov 2026 | The client follows no HTTP redirects | urllib forwards the Authorization header on a redirect; the token must only reach the configured host |
| 30 Nov 2026 | Package, module and repo are named `microsoft-copilot-studio-metadata-mcp`, a personal project under `tdries` | Decision of Tim. One name everywhere, matching the repository |
| 30 Nov 2026 | `DATAVERSE_URL` must match `scheme://host[:port]` exactly | The token goes to this host. One strict shape leaves no room for user info, blanks or parser differences |
| 30 Nov 2026 | Same quality setup as the two Tableau servers: pinned actions, CodeQL, Scorecard, fuzzing, contract test, signed releases | One standard across the servers, and the checks found three decoder and address bugs on day one |
| 1 Dec 2026 | Official Copilot Studio and Dataverse icons appear in the diagrams, unmodified and with the product names | Microsoft's icon terms allow diagrams and documentation, and rule out using a product icon to represent your own product |
| 1 Dec 2026 | The Copilot Studio icon also sits next to the words "Copilot Studio agents" above the title, in place of the robot mark | Decision of Tim. It labels the product named beside it. Note the term "don't use Microsoft product icons to represent your product": revisit if Microsoft objects |
| 2 Dec 2026 | The PyPI package keeps the full name `microsoft-copilot-studio-metadata-mcp` | Decision of Tim. One name everywhere. Known risk: PyPI can remove a project after a trademark complaint; revisit if Microsoft objects |
| 2 Dec 2026 | A release lists the version in the MCP registry from the workflow, with GitHub OIDC, only after a PyPI upload | No token to store, and the registry checks the PyPI README |
