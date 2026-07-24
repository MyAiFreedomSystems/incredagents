# Team Composition — <TEAM_NAME>

## Roster

| Agent Name | Role | Folder Path | Core Skills |
|---|---|---|---|
| <AGENT_NAME_1> | <ROLE_1> | <AGENT_PATH_1> | <SKILLS_1> |
| <AGENT_NAME_2> | <ROLE_2> | <AGENT_PATH_2> | <SKILLS_2> |
| <AGENT_NAME_3> | <ROLE_3> | <AGENT_PATH_3> | <SKILLS_3> |

## Role Map

Each agent serves a specific function in the team:

| Role | Agent | Function |
|---|---|---|
| Orchestrator | <ORCHESTRATOR_AGENT> | Dispatches tasks, tracks convergence, resolves disagreements |
| Advisor | <ADVISOR_AGENT> | Reviews plans for second-order consequences and blind spots |
| Builder | <BUILDER_AGENT> | Implements approved plans, produces artifacts |
| QA | <QA_AGENT> | Verifies outputs against requirements, catches regressions |
| Linter | <LINTER_AGENT> | Checks correctness, schemas, contracts, and style |
| Kaizen | <KAIZEN_AGENT> | Continuous improvement — leaves everything better than found |
| Logger | <LOGGER_AGENT> | Read-only audit trail, compresses raw output |

_Remove rows that don't apply to your team. Add rows for custom roles._

## Adding and Removing Agents

- **To add an agent:** Provision the agent first via `provision-agent`, then add
  their entry to the roster table above. Update the registry at
  `$GOVERNANCE_HOME/config/team_registry.yaml`.
- **To remove an agent:** Move their roster entry to the Retired Agents section
  below. Mark their registry status as `archived` — never delete.

## Retired Agents

| Agent Name | Role | Retired Date | Reason |
|---|---|---|---|
| _(none yet)_ | | | |

---

_Last updated: <LAST_UPDATED>_
