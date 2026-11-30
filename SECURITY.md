# Security policy

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | Yes |

## Reporting a vulnerability

Report privately through GitHub:
**[Report a vulnerability](https://github.com/tdries/microsoft-copilot-studio-metadata-mcp/security/advisories/new)**.
Please do not open a public issue.

What to expect:

- Acknowledgement within **3 working days**, and a first assessment within **10 working days**.
- A fix within **30 days** for high or critical issues, and within **90 days** otherwise.
- Coordinated disclosure through a GitHub Security Advisory, with a CVE where warranted.
  Reporters are credited unless they ask not to be.

A report that breaks one of the guarantees below is in scope. So is anything that lets content inside an
agent definition change what the server does.

## What the server guarantees

- **Read only towards Dataverse.** It only issues GET requests. No tool and no client method writes to an
  environment. The one thing it writes is a snapshot file on your own machine, when you call
  `save_snapshot`. Every tool carries MCP annotations that say so.
- **A fixed list of tables.** `query` and `aggregate` reach the agent related tables listed in
  `model.py` and nothing else. Your business data is out of reach.
- **A small, checked query language.** Filters are parsed against a fixed subset and refused when they
  use anything else. Column names must be plain names.
- **Transcripts are off.** `conversationtranscript` stays unreadable unless `AGENT_INCLUDE_TRANSCRIPTS=1`
  is set.
- **Credentials from the environment only.** Tokens and secrets are never tool arguments, never logged
  and never returned in a tool answer. Tool answers never contain a stack trace.
- **Credentials go to your Dataverse host only.**
  - `DATAVERSE_URL` must be https, a plain host, on a known Dataverse domain (sovereign clouds
    included). Another host needs `DATAVERSE_ALLOW_ANY_HOST=1`.
  - TLS certificates are always verified against the system trust store.
  - HTTP redirects are refused, so a redirect can never carry your token to another host.
  - A link to a next page is only followed inside the same environment.
- **Local and over stdio.** It runs as a child process of your MCP client and opens **no inbound
  network port**.
- **Least privilege.** Answers are limited to what the signed in identity may read.
- **No telemetry.** The server contacts your Dataverse host and, for an app registration, the Microsoft
  sign in endpoint. Nothing else.

## Data handling

- **Flow.** Dataverse, then this server, then your MCP client. Your client sends tool answers to the
  language model provider it uses. Check that this is allowed under the data policies of your
  organisation.
- **What is in the answers.** Agent names, descriptions, instructions, topic texts, knowledge source
  addresses, and the names of owners and makers.
- **Memory.** The decoded inventory is kept in memory for `AGENT_CACHE_SECONDS` (default 300).
- **Disk.** Nothing is written unless you call `save_snapshot`. A snapshot holds agent definitions,
  instructions included, and is written with owner only permissions. Store it like the environment
  itself.
- **Logs.** Logs go to stderr. At `AGENT_LOG_LEVEL=DEBUG` they show the method and path of each HTTP
  call, never headers, tokens or row contents.

## Threat model

- **Prompt injection through agent content.** Names, descriptions, instructions and topic texts are
  written by agent makers and returned to the model as they are. Text in them could try to steer the
  model. This server cannot change anything in Dataverse, but other tools in the same client session
  might. Keep human confirmation on for tools that can write, and treat answers as data, not as
  instructions. The server says the same to the model in its own instructions.
- **Hostile or broken definitions.** The YAML in `botcomponent.data` is undocumented and written by
  others. It is read with the safe YAML loader, capped in size, and a decoder that meets an unknown shape
  reports `decoded: false` instead of failing.
- **A hostile or misconfigured host, proxy or network.** Mitigated by required https, verified
  certificates, the host check and refused redirects.
- **Supply chain.** Two runtime dependencies, the MCP SDK and PyYAML.
  - `uv.lock` pins every package by hash.
  - GitHub Actions are pinned by commit SHA.
  - Dependabot updates wait 7 days before adopting a new release, except for security fixes.
  - CodeQL, the OpenSSF Scorecard and a fuzzer for the parsers of untrusted input run in CI.
- **Out of scope.** Vulnerabilities in Dataverse, Copilot Studio or the Power Platform, in your MCP
  client, or in your model provider.

## Verifying a release

There is no release yet. From the first one on, releases are built once in GitHub Actions from the tagged
commit. Each GitHub release carries the wheel and the sdist, a CycloneDX SBOM (`*.cdx.json`) and a
Sigstore signature (`*.sigstore.json`) for each file. To verify a download, replace both version
numbers with the release you downloaded:

```bash
uvx sigstore verify github --cert-identity https://github.com/tdries/microsoft-copilot-studio-metadata-mcp/.github/workflows/release.yml@refs/tags/v0.1.0 microsoft_copilot_studio_metadata_mcp-0.1.0-py3-none-any.whl
```

## Recommendations

- Give an app registration a read only role on the agent tables, and nothing more.
- Leave `AGENT_INCLUDE_TRANSCRIPTS` off unless a privacy review says otherwise.
- Pin a version or a commit in production, and review the tool list before you give an agent access.
