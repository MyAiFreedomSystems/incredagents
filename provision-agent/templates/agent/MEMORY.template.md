# MEMORY — Agent Memory Structure

## Long-Term Facts

_Facts that persist across sessions. Update sparingly — only when something is
confirmed and durable._

- Provisioned: <PROVISIONED_DATE>
- Handler: <HANDLER_NAME>
- Project: <PROJECT_NAME>
- Role: <ROLE_DESCRIPTION>

## Session Scratchpad

_Working memory for the current session. Cleared on session end. Use for tracking
in-progress tasks, hypotheses, and temporary state._

_(Empty — populated during active sessions.)_

## Learning Log

_What this agent has learned from past sessions. Patterns, pitfalls, effective
approaches. Append-only._

_(Empty — populated as sessions accumulate.)_

---

_This memory file is scoped to <AGENT_NAME>. It is separate from the governance
nucleus memory and from other agents' memory files._
