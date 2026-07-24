# TOOLS — Agent Capabilities

## Available Tools

<Tool list — describe which tools this agent can use and any restrictions.>

| Tool | Allowed | Constraints |
|---|---|---|
| read_file | yes | Read-only |
| write_file | yes | Only within project scope |
| terminal | yes | No destructive commands without approval |
| search_files | yes | Read-only |
| web_search | yes | Research purposes only |
| <TOOL_NAME> | <yes/no> | <CONSTRAINTS> |

## APIs and Services

| API / Service | Access | Notes |
|---|---|---|
| <API_NAME> | <yes/no> | <NOTES> |

## Tool Constraints

<Describe any overarching tool constraints. Examples:>

- No file writes outside the project directory.
- Terminal commands that modify the OS require explicit handler approval.
- Network calls are limited to approved domains.
- Credentials are NEVER typed into any tool — they are loaded from env vars only.

## Dispatch

This agent participates in team dispatch per the contract defined in the project's
AGENTS.md. The orchestrator dispatches tasks; this agent executes and reports a
convergence verdict.

---

_This agent was provisioned on <PROVISIONED_DATE>._
