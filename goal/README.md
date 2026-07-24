# IncredAgents `/goal` — Structured Autonomous Execution Engine

The `/goal` command that makes Claude Code actually finish what it starts.

## Why This Exists

Claude Code shipped a native `/goal` in v2.1.139 (May 2026). It accepts an objective
and runs until done or until it hits the 500-turn safety cap. That is the problem:
it has no planning discipline. No verifiable Definition of Done. No out-of-scope
boundaries. No idea whether it succeeded or just gave up.

The community responded with two separate projects:

- **jthack/claude-goal** — SQLite state machine with pause/resume/complete/clear
  and a Stop hook that prevents Claude from ending the session prematurely.
- **robonuggets/plan-for-goal** — Structured planning discipline with 11 locked
  sections, verifiable DoD, acceptance criteria, and turn budgets.

Neither one does both. And neither one integrates with real infrastructure.

**IncredAgents `/goal` fuses them and adds a launch layer that wires three
infrastructure systems together so the goal doesn't just run — it phones home.**

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    /goal <objective>                     │
├─────────────────────────────────────────────────────────┤
│  PHASE 1: PLAN                                          │
│  11 locked sections · verifiable DoD · turn budget      │
│  Out of scope boundaries · acceptance criteria          │
│  → writes ./plans/{slug}_{date}.md                      │
├─────────────────────────────────────────────────────────┤
│  PHASE 2: LAUNCH                                        │
│  ┌──────────────┐ ┌────────────┐ ┌───────────────────┐  │
│  │ Swarm        │ │ Telegram   │ │ Remote Control    │  │
│  │ Heartbeat    │ │ alert to   │ │ session link to   │  │
│  │ monitors     │ │ the user's     │ │ claude.ai/code    │  │
│  │ nemotron +   │ │ phone      │ │ for mobile steer  │  │
│  │ deepseek     │ │            │ │                   │  │
│  └──────────────┘ └────────────┘ └───────────────────┘  │
├─────────────────────────────────────────────────────────┤
│  PHASE 3: EXECUTE                                       │
│  Turn by turn · acceptance criteria tracking            │
│  Token/time accounting · session ledger logging         │
│  Stop hook prevents premature session end               │
├─────────────────────────────────────────────────────────┤
│  PHASE 4: COMPLETION AUDIT                              │
│  6-step evidence audit against real files               │
│  No "feels done" claims — proof or keep working         │
└─────────────────────────────────────────────────────────┘
```

### The Launch Layer

When a goal starts, three things fire simultaneously:

1. **Agent Swarm Heartbeat** — Monitors `nemotron` and `deepseek` processes via
   `pgrep`. Reports health (healthy/degraded/critical) to WatchTower every 60
   seconds. Posts alerts on state changes. Keeps long-running agent swarms
   visible.

2. **Telegram Notification** — Sends goal title, objective, plan path, and a
   link to `claude.ai/code` directly to the user's phone via the Ezra bot. No more
   wondering whether the goal started.

3. **Remote Control Instructions** — Generates the `/rename` and
   `/remote-control` commands to make the session available from browser or
   mobile. the user can steer from anywhere.

### The Planning Discipline

Every objective goes through a structured planning pass BEFORE execution begins:

| Section | Purpose |
|---|---|
| **Brief** | 1-2 sentences. The goal, not the steps. |
| **Stack** | Tools, frameworks, APIs, models with versions. |
| **Scope** | What it does (and looks like, if visual). |
| **Out of Scope** | Explicit non-goals. At least 2. Load-bearing. |
| **Constraints** | Single file, no build step, no new deps, etc. |
| **Definition of Done** | ONE verifiable sentence. No vibe words. |
| **Acceptance Criteria** | 5-10 bullets, each independently true/false. |
| **Verification** | Exact commands to prove criteria are met. |
| **Turn Budget** | Stop after N turns. Cap at 100. |
| **References** | Links, files, screenshots. |
| **Risks** | Known failure modes. |

### The State Machine

Goals live in SQLite (`~/.claude/goal/goals.sqlite`) with this state model:

```
  [invoke] → active ⇄ paused
                ↓
           complete → archived
```

Every state transition:
- Updates the database with time/token accounting
- Logs an event to the events table
- Sends a Telegram notification to the user
- Logs to the session ledger (`00_SESSION_LEDGER.md`)

### The Completion Audit

No goal completes without a 6-step audit against real evidence:

1. Restate objective as concrete deliverables
2. Build a prompt-to-artifact checklist — map every requirement to evidence
3. **Inspect current files, outputs, and state** — do not recall from memory
4. Identify missing, incomplete, or weakly verified requirements
5. If anything is missing, **continue work** — do not proceed to complete
6. Only when the audit passes, mark complete

### The Stop Hook

The Stop hook in `~/.claude/settings.json` prevents Claude from ending the
session while a goal is active. It intercepts the session-end event, checks
for an active goal, and returns a `block` decision with the current objective
and instructions to continue. This keeps the goal running across turns
without the user having to manually re-prompt.

A safety cap of 500 Stop-hook continuations prevents infinite loops.

## Governance (IncredAgents Workspace Rules)

- **No deletion.** Archive only. Applies to files, DB rows, vector records.
- **Pacific Time.** All timestamps in `America/Los_Angeles`.
- **WatchTower proof surface.** Decisions, findings, and reports go to
  WatchTower, not just local artifacts.
- **Approval gates.** Destructive actions (deleting files, pushing to
  production, modifying cloud resources) require explicit the user approval.
  This is the only legitimate pause within an active goal per the
  Completion Law (Constitution Part 10).
- **Session ledger.** Every goal run is logged to `00_SESSION_LEDGER.md`
  with timestamps, plan path, DoD, turn count, and final state.

## Files

```
~/.claude/
├── commands/
│   └── goal.md              # Overrides native /goal → routes to skill
├── skills/
│   ├── goal/
│   │   ├── SKILL.md         # Skill definition (Phase 0-4 protocol)
│   │   ├── README.md        # This file
│   │   └── scripts/
│   │       └── goal.py      # Core engine (state, launch, audit, hooks)
│   └── plan-for-goal/
│       └── SKILL.md         # Companion planning skill (/plan-for-goal)
└── goal/
    └── goals.sqlite         # State database (auto-created)
```

## Commands

| Command | Action |
|---|---|
| `/goal <objective>` | Plan → Launch → Execute |
| `/goal --tokens 50k <objective>` | With soft token budget |
| `/goal --title "My Goal" <objective>` | With custom title |
| `/goal --plan ./plans/x.md <objective>` | With plan file path |
| `/goal status` | Show current goal state |
| `/goal pause` | Pause active goal (releases Stop hook) |
| `/goal resume` | Resume paused goal |
| `/goal complete` | Run completion audit, then complete |
| `/goal clear` | Archive current goal |
| `/plan-for-goal <brief>` | Draft a structured plan only (no execution) |

### CLI Equivalents

All commands also work directly via the Python script:

```bash
python3 ~/.claude/skills/goal/scripts/goal.py invoke "build a dashboard" --title "Dashboard"
python3 ~/.claude/skills/goal/scripts/goal.py status
python3 ~/.claude/skills/goal/scripts/goal.py pause
python3 ~/.claude/skills/goal/scripts/goal.py resume
python3 ~/.claude/skills/goal/scripts/goal.py complete
python3 ~/.claude/skills/goal/scripts/goal.py clear
python3 ~/.claude/skills/goal/scripts/goal.py update --tokens-used 5000 --time-used 120
python3 ~/.claude/skills/goal/scripts/goal.py launch --title "My Goal" --objective "build x"
python3 ~/.claude/skills/goal/scripts/goal.py telegram "custom notification message"
```

## Requirements

- `python3` (system)
- `sqlite3` (Python stdlib)
- `~/.claude/settings.json` with Stop hook entry
- `swarm_heartbeat.sh` at `scripts/swarm_heartbeat.sh`
- Telegram credentials in environment or your `.env` file:
  - `TELEGRAM_BOT_TOKEN`
  - `TELEGRAM_CHAT_ID`

## Prior Art

Built on the shoulders of:

- [jthack/claude-goal](https://github.com/jthack/claude-goal) (MIT) — state
  management, pause/resume, Stop hook integration
- [robonuggets/plan-for-goal](https://github.com/robonuggets/plan-for-goal)
  (CC BY 4.0) — 11-section planning discipline, verifiable DoDs
- Claude Code native `/goal` (v2.1.139, May 2026) — the built-in that needed
  structure bolted on

## Why This Is Brilliant

**It closes the loop.** Most AI coding agents start tasks and drift. They
accept vague objectives, have no verifiable success criteria, and can't tell
you whether they actually finished or just ran out of turns. IncredAgents
`/goal` forces planning before action, demands evidence before claiming
completion, and keeps the user in the loop through infrastructure that already
exists — Telegram for alerts, WatchTower for process monitoring, Remote
Control for mobile steering.

**It is infrastructure-aware.** A goal doesn't run in a vacuum. Long-running
agent processes need monitoring. The human needs to know the goal started
and where to find it. The session needs to survive across turns without
manual re-prompting. Three separate problems solved by wiring systems that
were already built.

**It replaces vibes with evidence.** The Definition of Done is one verifiable
sentence. Acceptance criteria are independently true/false. The completion
audit inspects real files — not memory, not intention, not "I think I did
that." If the audit fails, the goal continues. No exceptions.
