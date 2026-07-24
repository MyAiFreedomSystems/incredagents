# BUNDLE.md — IncredAgents-Skills

The 12-skill bundle for agentic coding teams. This document covers installation
order, shared contracts between skills, verification, and a single-model
minimum viable path.

## Install Order

Skills are self-contained directories but form an implicit dependency chain.
Install in this order for a working system:

### Tier 1 — Foundation (install first)

1. **kaizen/** — continuous improvement discipline loaded at session start
2. **pre-build-sop/** — forces preparation before any build
3. **wrapup/** — end-of-session archival (depends on nothing, everything depends on it)

### Tier 2 — Planning & Execution (install second)

4. **goal/** — structured goal creation and tracking
5. **brief-me/** — team advisory reporting
6. **graphics/** — canonical visual asset generation

### Tier 3 — Team Infrastructure (install third)

7. **moe-build-team/** — mixture-of-experts build dispatch
8. **routing-matrix/** — task-to-skill routing with fallback chains
9. **provision-project/** — project folder scaffolding

### Tier 4 — Agent Provisioning (install fourth)

10. **provision-agent/** — individual agent identity and scoping
11. **provision-team/** — coordinated agent team assembly
12. **hooks-guide/** — Hermes pre-tool-use hook reference

### Quick install

```bash
# Clone and run the onboarding script (handles everything)
python3 onboard.py

# Or manually copy all 12 skill dirs to your platform
for skill in brief-me goal graphics hooks-guide kaizen moe-build-team \
             pre-build-sop provision-agent provision-project provision-team \
             routing-matrix wrapup; do
  cp -R "$skill" ~/.hermes/skills/
done
```

## Shared Contracts

All 12 skills agree on these conventions. Breaking them breaks the bundle.

### 1. SKILL.md format

Every skill directory contains a `SKILL.md` with YAML frontmatter:

```yaml
---
name: skill-name
description: One-line purpose
triggers:
  - keyword pattern 1
  - keyword pattern 2
platforms: [claude-code, hermes-agent, openclaw, codex, cursor, antigravity, opencode]
---
```

### 2. Environment variable naming

All API keys follow `PROVIDER_API_KEY` or `PROVIDER_KEY` convention. Secrets are
stored in `.env` files with `chmod 0600`, never committed. The canonical
template is `.env.example` at the repo root.

### 3. Provider routing

Skills that dispatch to specific LLM providers reference the model by
capability, not by name. The routing-matrix resolves capability to provider
at runtime:

| Capability | Default providers |
|---|---|
| `fast` | Claude Haiku, GPT-4o-mini |
| `reason` | Claude Sonnet, DeepSeek-V3 |
| `code` | Claude Sonnet, Codex |
| `vision` | Claude Sonnet, Gemini 2.5 Pro |
| `creative` | Claude Opus, GPT-4o |
| `local` | Ollama (any installed model) |

### 4. Governance path

All skills reference governance files relative to a project root:
- `CLAUDE.md` / `AGENTS.md` — project-level agent instructions
- `Hard Rules` — immutable behavioral constraints
- Observability and ledgers live in the project, not the skill

### 5. Handoff protocol

Skills that dispatch work to other skills use the standard handoff format:
```
HANDOFF: <source-skill> → <target-skill>
  task: <one-line description>
  context: <path or summary of relevant context>
  expected: <what should come back>
```

### 6. Error handling

All skills return structured errors:
```json
{"status": "error", "code": "ERROR_CODE", "message": "human-readable", "detail": "..."}
```

## Verify Checklist

Run these checks after installation to confirm the bundle is operational.

### Quick verify

```bash
# 1. Count skill directories (should be 12)
ls -d */ | grep -v assets | grep -v .git | wc -l

# 2. Every skill dir has a SKILL.md
for d in */; do [ -f "$d/SKILL.md" ] && echo "✓ $d" || echo "✗ $d MISSING SKILL.md"; done

# 3. Run onboard.py dry-run
python3 onboard.py --dry-run --non-interactive

# 4. Check .env.example has all expected keys
grep -c "_KEY=" .env.example

# 5. No shell scripts have +x (only Python files should be executable)
find . -name "*.py" -perm +111 | wc -l  # should be > 0
find . -name "*.sh" -perm +111 | wc -l  # should be 0
```

### Per-skill verification

| Skill | Verify by |
|---|---|
| kaizen | Agent loads it: "kaizen discipline active" |
| pre-build-sop | Agent pauses before building: "pre-build-sop triggered" |
| wrapup | Run `python3 onboard.py --show` — config JSON prints |
| goal | Run `python3 goal/scripts/goal.py` — prints goal board |
| brief-me | Agent responds to `/brief-me` with advisory report |
| graphics | Agent loads style picker when asked for an image |
| moe-build-team | Agent dispatches build to multi-model panel |
| routing-matrix | Agent routes a task to the correct skill |
| provision-project | Run and check for AGENTS.md + CLAUDE.md creation |
| provision-agent | Agent identity with scoped skill access created |
| provision-team | Team of agents with handoff protocols assembled |
| hooks-guide | Agent responds to hook configuration queries |

### Smoke test

```bash
# The full smoke test: onboard in dry-run mode, verify all 12 skills found
python3 onboard.py --dry-run 2>&1 | grep -c "skill.*director"
# Expected output: 1 (matching "12 skill director")
```

## Single-Model Minimum Viable Path

You don't need 7 LLM providers to use this bundle. Here's the minimum path
with a single model.

### What you need

- **1 model** — Claude Sonnet (recommended) or DeepSeek-V3 or GPT-4o
- **1 API key** — set as `ANTHROPIC_API_KEY` (or equivalent)
- **Python 3.10+** — stdlib-only, no pip installs required

### Which skills work with one model

All 12 skills are designed for model-agnostic operation. With a single model:

| Skill | Single-model behavior |
|---|---|
| brief-me | Generates the full advisory report (no model dispatch) |
| goal | Reads/writes goals locally |
| graphics | Generates image prompts (image gen needs FAL_KEY) |
| hooks-guide | Reference-only, no model calls |
| kaizen | Loaded as context, no model calls |
| moe-build-team | Runs all roles sequentially on the single model |
| pre-build-sop | Loaded as context, no model calls |
| provision-agent | Creates identity files locally |
| provision-project | Scaffolds directories locally |
| provision-team | Creates team config locally |
| routing-matrix | Routes to the only available model |
| wrapup | Archives sessions locally |

### Setup (single-model)

```bash
# 1. Clone
git clone https://github.com/your-org/IncredAgents-Skills.git
cd IncredAgents-Skills

# 2. Set your one API key
echo 'ANTHROPIC_API_KEY=sk-ant-...' > .env
chmod 0600 .env

# 3. Install skills (non-interactive, single platform)
python3 onboard.py --non-interactive

# 4. Verify
ls ~/.hermes/skills/ | wc -l   # should print 12

# 5. Start a session and try /brief-me or /goal
```

### What you lose with one model

- **Parallel execution** — moe-build-team runs roles sequentially instead of in
  parallel across models
- **Specialist quality** — coding tasks use the generalist model instead of a
  code-specialized one
- **Cost optimization** — fast/cheap models can't handle routing-matrix
  fallbacks separately

### Adding more models later

Run `python3 onboard.py` again and select additional platforms. Each platform
can bind different models. The routing-matrix automatically routes to the best
available model for each task.

## Troubleshooting

### "No SKILL.md files found"

You're not in the repo root. `cd` to the IncredAgents-Skills directory.

### ".env permissions permissive"

Run: `chmod 0600 .env` (or the platform-specific path).

### "hermes: command not found" (or any platform CLI)

The skill install worked but the platform CLI isn't on your PATH. Install the
CLI from its source and re-run `python3 onboard.py`.

### Skills installed but agent doesn't load them

Restart your agent. Most platforms scan the skills directory at startup, not
dynamically.
