# Security

## Reporting a problem

Report it privately through "Report a vulnerability" on the repository's Security tab, with a description
and the steps to reproduce. Please do not open a public issue for a vulnerability. You get an answer within five working days.

## What the server is built to guarantee

* It only issues GET requests to Dataverse.
* `query` and `aggregate` reach a fixed list of agent related tables, set in code.
* Conversation transcripts stay unreadable unless `AGENT_INCLUDE_TRANSCRIPTS=1` is set.
* Tokens are sent to the configured Dataverse host only.
* Tool answers never contain tokens or stack traces.

A report that breaks one of these is in scope. So is anything that lets content inside an agent definition
change what the server does.

## What you should know when you run it

* The server sees what its identity may read. Give an app registration a read only role.
* Snapshot files contain agent definitions, instructions included. Store them like the environment itself.
* Agent names, instructions and topic texts are passed to your AI assistant. They were written by makers
  and are marked as data in the server's instructions, but treat a shared environment with care.
