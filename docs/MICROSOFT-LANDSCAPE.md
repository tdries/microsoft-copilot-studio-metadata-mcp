# What Microsoft already offers (checked 27 November 2026)

The server should complement these, not rebuild them. Recheck before quoting: this area moves monthly.

| Surface | Gives | Stops at |
|---|---|---|
| Copilot Studio | Every detail of one agent | No view across agents or environments |
| Power Platform admin center, inventory | All Copilot Studio and Agent Builder agents in the tenant with owner and environment; in preview also authentication, model, channels, sharing, connectors. API and Azure Resource Graph | Summaries only: no topics, flows or individual knowledge sources. Published version |
| Agent 365 registry (Microsoft 365 admin center) | One registry across platforms. Per agent a details pane: instructions, capabilities, knowledge sources (sites, files, web addresses), tools down to the connector operation. Approve, block, reassign, export | One agent at a time, read only, not every agent reports the detail. Topics, flows and change history are not documented |
| Agent 365 Tools view | Every MCP server, plugin, skill and connector, with blocking. Connector usage per agent in preview | Tool level, not topic level |
| Agent 365 Agent Map | How agents connect to people, data and tools | Agent 365 or E7 licence |
| Agent 365 dashboard and spend controls | Adoption, spending limits, cost alerts | Usage and cost, not content |
| Copilot Agent Kit (Power CAT, free) | Inventory dashboard reading the same Dataverse tables | Self installed, needs system administrator on every environment |
| Dataverse MCP server | Generic `read_query` on any table | Raw rows, charged outside Copilot Studio |
| Foundry Control Plane | Inventory of Foundry agents, SRE Agent, Logic Apps agent loops, custom agents | Copilot Studio is not a supported platform. Scope is one subscription |

Licensing, from the Agent 365 service description: registry, tools registry, connected platforms, governance
actions, audit logs and first party cost management are core. Graph API access to the registry, the Agent
Map, rules, policy templates and data loss prevention for agents are premium (Agent 365 or E7).

Ignite 2026 added: tools registry generally available, export of agent activity to Azure Monitor, an action
center for inactive and ownerless agents (preview), management across tenants (preview). Nothing on
instructions, topics, flows, drafts, versioning or change tracking.

Foundry, for when the server grows there: the Agent Service REST API returns an agent definition with
model, instructions and tool configuration, and lists versions per agent.

## Sources

* https://learn.microsoft.com/en-us/microsoft-365/admin/manage/agent-details
* https://learn.microsoft.com/en-us/microsoft-365/admin/manage/agent-registry
* https://learn.microsoft.com/microsoft-agent-365/admin/agent-tools-overview
* https://learn.microsoft.com/microsoft-365/admin/manage/agent-map
* https://learn.microsoft.com/en-us/office365/servicedescriptions/microsoft-agent-365/microsoft-agent-365
* https://techcommunity.microsoft.com/blog/agent-365-blog/whats-new-in-microsoft-agent-365-ignite-2026/4571753
* https://learn.microsoft.com/en-us/power-platform/admin/power-platform-inventory
* https://learn.microsoft.com/en-us/microsoft-copilot-studio/admin-agent-inventory
* https://learn.microsoft.com/en-us/microsoft-copilot-studio/guidance/kit-agent-inventory
* https://learn.microsoft.com/power-apps/maker/data-platform/data-platform-mcp
* https://learn.microsoft.com/en-us/azure/foundry/control-plane/how-to-manage-agents
* https://learn.microsoft.com/rest/api/aifoundry/aiagents
* https://learn.microsoft.com/en-us/power-apps/developer/data-platform/reference/entities/bot
* https://learn.microsoft.com/en-us/power-apps/developer/data-platform/reference/entities/botcomponent
