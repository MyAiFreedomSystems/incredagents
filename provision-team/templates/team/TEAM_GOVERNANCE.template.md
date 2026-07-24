# Team Governance — <TEAM_NAME>

## How We Coordinate

### Task Flow

1. **Orchestrator receives a task** from the handler or from an upstream system.
2. **Orchestrator decomposes** the task into assignable units.
3. **Orchestrator dispatches** each unit to the appropriate agent via the dispatch
   mechanism configured in the project's AGENTS.md.
4. **Agent executes** and reports a convergence verdict: `pass`, `fail`, or
   `needs-revision`.
5. **Orchestrator resolves disagreements.** If two agents produce conflicting
   verdicts, the orchestrator adjudicates — not the agents themselves.
6. **Logger records** the full sequence for audit.

### Dispatch Contract

This team uses the dispatch contract defined in the project scaffold (see
`provision-project` skill):

| Rule | Description |
|---|---|
| Sequential dispatch | Agents run in sequence order. No two agents work on the same task simultaneously. |
| Convergence voting | Each agent reports pass/fail/needs-revision. The orchestrator decides. |
| Evidence required | "Pass" must cite specific evidence. "Fail" must cite specific errors. |
| No side channels | All coordination goes through the orchestrator. Agents do not reassign work to each other. |

### Approval Rules

- **Build tasks:** Orchestrator approves after all reviewers pass.
- **Critical changes (credentials, config, governance):** Requires handler approval in
  addition to team convergence.
- **Routine changes:** Orchestrator approval suffices after team convergence.

### Escalation Paths

1. **Agent disagrees with verdict** → Escalate to orchestrator.
2. **Orchestrator cannot resolve** → Escalate to handler.
3. **Agent encounters a block it cannot resolve** → Report to orchestrator with
   specifics (what was tried, what failed, what's needed).

### Disagreement Resolution

When two agents disagree on a verdict:

1. Each agent writes their reasoning and evidence.
2. The orchestrator reads both positions.
3. The orchestrator rules. The ruling is binding.
4. If the orchestrator's ruling introduces new concerns, cycle back to the
   relevant agent for re-review.

## Custom Orchestration

_If this team requires orchestration beyond the standard dispatch contract, document
it here. Do not invent custom orchestration during provisioning — mark it as a pending
task and return to it after the team is assembled._

**Custom orchestration needed:** <YES/NO>
**Pending tasks:** <DETAILS>

---

_Last updated: <LAST_UPDATED>_
