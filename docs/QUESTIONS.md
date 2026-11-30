# What people want to know about their agents

This catalogue drove the design of the server. Every question is mapped to the tool that answers it.
Questions the Dataverse tables cannot answer are listed at the end, with the place to get them instead.

Legend for the last column: **yes** means answered by a decoded tool, **query** means answered with
`query` or `aggregate`, **snapshots** means it needs two or more saved snapshots.

## 1. Inventory: what do we have?

| Question | Tool | Covered |
|---|---|---|
| How many agents exist in this environment? | `server_info` | yes |
| List all agents with owner, dates and status | `list_agents` | yes |
| How many agents per owner, language or template? | `aggregate(table="bot", by=...)` | query |
| Which agents were created this quarter? | `query(table="bot", filter="createdon gt ...")` | query |
| What is one agent made of? | `get_agent` | yes |
| How big is each agent (topics, actions, knowledge)? | `list_agents` | yes |
| Which agents use generative orchestration, which are classic? | `list_agents` (orchestration) | yes |
| Which agents came in through a managed solution? | `query(table="bot", filter="ismanaged eq true")` | query |

## 2. Ownership and lifecycle: who and when?

| Question | Tool | Covered |
|---|---|---|
| Who built what? | `list_agents(owner_contains=...)` | yes |
| Which agents were never published? | `list_agents(published=false)` | yes |
| Which agents have changes that are not published yet? | `inventory_health(category="lifecycle")` | yes |
| Which agents have not been touched for six months? | `inventory_health` (stale, `stale_days`) | yes |
| Whose last publish failed? | `inventory_health` (last_publish_failed) | yes |
| Which agents failed provisioning or miss a licence? | `inventory_health` (not_provisioned) | yes |
| Which agents point at a flow or connection that is gone or not readable? | `inventory_health` (unresolved_dependency) | yes |
| Which agents does a leaver own? | `list_agents(owner_contains=...)` | yes |
| Which agents are owned by a disabled account? | `query(table="systemuser", filter="isdisabled eq true")`, then `list_agents` | query |

## 3. Security and access: who can use it, with whose rights?

| Question | Tool | Covered |
|---|---|---|
| Which agents require no sign in? | `inventory_health` (no_authentication) | yes |
| Which of those can reach knowledge or actions? | same rule, severity high | yes |
| Which agents are open to any user? | `inventory_health` (open_to_any_user) | yes |
| Which agents are limited to security groups, and which groups? | `get_agent` (authorized_group_ids) | yes |
| Which actions run on the maker's own credentials for every user? | `find_agents_using("Maker", kind="credential_mode")` | yes |
| Which agents may answer from general model knowledge? | `list_agents` (model_knowledge) | yes |
| Which agents have web browsing switched on? | `inventory_health` (web_browsing) | yes |
| Which agents run with low content moderation? | `inventory_health` (low_content_moderation) | yes |
| Which topics call HTTP endpoints directly, and which ones? | `find_agents_using("", kind="http_url")` | yes |
| Which agents can be called by other agents? | `get_agent` (connectable_by_other_agents) | yes |
| Which agents ask the user to sign in inside a topic? | `find_agents_using("OAuthInput", kind="topic_step")` | yes |

## 4. Knowledge and data: what does it know?

| Question | Tool | Covered |
|---|---|---|
| Which SharePoint sites feed which agents? | `find_agents_using("", kind="knowledge_site")` | yes |
| Which agents share one knowledge source? | `find_agents_using("<site>")` | yes |
| Which agents use public websites as knowledge? | `find_agents_using("public", kind="knowledge_type")` | yes |
| Which agents search Dataverse tables? | `find_agents_using("", kind="dataverse_search")` | yes |
| Which agents carry uploaded files, and which files? | `find_agents_using("", kind="file")` | yes |
| Does a knowledge source use the user's or the maker's credentials? | `get_agent` (knowledge, credential_mode) | yes |
| Which agents have no knowledge at all? | `list_agents` (knowledge_source_count) | yes |

## 5. Tools, connections and flows: what can it do?

| Question | Tool | Covered |
|---|---|---|
| Which connectors are in use, by how many agents? | `find_agents_using("", kind="connector")` | yes |
| Which agents can send mail, post in Teams, write to a system? | `find_agents_using("SendEmail", kind="operation")` | yes |
| What breaks when this connection is removed? | `find_agents_using("<connection>")` | yes |
| What breaks when this flow is changed? | `find_agents_using("<flow>", kind="flow")` | yes |
| Which agents use MCP servers, and which ones? | `find_agents_using("MCP", kind="action_kind")` | yes |
| Which agents call other agents? | `find_agents_using("agent", kind="action_kind")` | yes |
| Which actions ask the user for confirmation first? | `get_component` (confirmation) | yes |
| What inputs and outputs does an action have? | `get_component` | yes |
| Which actions have no description for the orchestrator? | `inventory_health` (action_without_description) | yes |
| Which environment variables and AI Builder models are used? | `find_agents_using("", kind="environment_variable")` | yes |

## 6. Logic: what is it told to do, and how?

| Question | Tool | Covered |
|---|---|---|
| What are the instructions of this agent? | `get_agent` | yes |
| Which agents mention a policy, a product or a phrase? | `search` | yes |
| Which topics are custom, which come from the template? | `get_agent(detail="full")` | yes |
| What triggers a topic, and with which phrases? | `get_component` | yes |
| What steps does a topic take? | `get_component` (step_kinds, raw_yaml) | yes |
| Which topics hand over to a person? | `find_agents_using("TransferConversation", kind="topic_step")` | yes |
| Which topics use generative answers? | `find_agents_using("SearchAndSummarizeContent", kind="topic_step")` | yes |
| Which conversation starters does an agent offer? | `get_agent` | yes |
| Which model does an agent ask for? | `find_agents_using("", kind="model")` | yes |

## 7. Hygiene and quality: is it in good shape?

| Question | Tool | Covered |
|---|---|---|
| Which agents still carry a default name? | `inventory_health` (default_name) | yes |
| Which agents are empty shells? | `inventory_health` (empty_agent) | yes |
| Which agents have instructions of only a line? | `inventory_health` (thin_instructions) | yes |
| Which agents are copies of each other? | `inventory_health` (duplicate_instructions) | yes |
| How do two variants of an agent differ? | `compare_agents` | yes |
| Which agents hold parts this server cannot read yet? | `verify_model` | yes |
| Give me the five most urgent findings | `inventory_health(severity="high")` | yes |

## 8. Change over time: what moved?

| Question | Tool | Covered |
|---|---|---|
| What changed since last week? | `diff_snapshot(older=...)` | snapshots |
| Which agents were added or removed this month? | `diff_snapshot` | snapshots |
| Did anyone switch off authentication? | `diff_snapshot` (settings) | snapshots |
| Which topics of this agent were edited? | `diff_snapshot` (components_changed) | snapshots |
| Keep a record of today's state | `save_snapshot` | yes |

## 9. Channels and reach

| Question | Tool | Covered |
|---|---|---|
| Which agents are packaged for Teams or Microsoft 365 Copilot? | `list_agents` (channels) | yes |
| Which languages do the agents speak? | `aggregate(table="bot", by="language")` | query |

## 10. Conversations (off by default)

Conversation transcripts are personal data. The table is only readable when an administrator sets
`AGENT_INCLUDE_TRANSCRIPTS=1`, and many roles cannot read it at all.

| Question | Tool | Covered |
|---|---|---|
| How many conversations per agent? | `aggregate(table="conversationtranscript", by="_bot_conversationtranscriptid_value")` | query |
| When was an agent last used? | `query(table="conversationtranscript", orderby="conversationstarttime desc", top=1)` | query |

## What these tables cannot answer

| Question | Where the answer lives |
|---|---|
| How many sessions and active users does an agent have? | Agent 365 in the Microsoft 365 admin center |
| What does an agent cost, and how many credits did it burn? | Agent 365 cost management, Power Platform admin center |
| Which licences cover which agents? | Microsoft 365 admin center |
| What is inside the documents an agent uses? | SharePoint (only the pointer is stored) |
| Which Graph permissions does the agent identity hold? | Microsoft Entra, Agent 365 registry |
| Exactly which users is an agent shared with? | `principalobjectaccess` in Dataverse (planned) |
| What about agents from Agent Builder, SharePoint or Foundry? | Agent 365 registry; Foundry Agent Service API (planned) |
| Which data loss prevention policy applies? | Power Platform admin center |

The roadmap in the README says which of these the server will pick up next.
