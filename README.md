# IncredAgents Skills

Shared AI agent skills exported from the user's IncredAgents workspace for the team.

## Quick Start

```bash
# Clone the repo
git clone https://github.com/your-org/IncredAgents-Skills.git
cd IncredAgents-Skills

# Run the interactive onboarding script (stdlib-only Python, no installs)
python3 onboard.py

# Or preview what it will do:
python3 onboard.py --dry-run
```

The onboarding script:
- Auto-detects your OS, Python, Docker, Ollama, and running graph databases
- Discovers which API keys your skills need by scanning all SKILL.md files
- Prompts only for keys relevant to your selected platform(s) (hidden input via getpass)
- Installs skills to the correct directory for each platform
- Writes `.env` files with 0600 permissions
- Supports Claude Code, Hermes Agent, OpenClaw, Codex, Cursor, Antigravity, and OpenCode

## Skills included

### `brief-me/`
Slash-invoked as `/brief-me`. The user's single trigger to receive a team
advisory report on a decision or research topic the conversation already
established. The agent is the assembler, not a voice in the brief. Voices
(Advisor, Kaizen, Linter, Builder, plus any others named) present options for
the user to decide. Pushes to Watchtower's owner-only briefs surface.

- Entry: `brief-me/SKILL.md`

### `graphics/`
Canonical graphics skill. One entry point for every visual asset — graphics,
images, infographics, banners, slides, diagrams, logos, mockups, posters.
Eight curated styles (A–H) with example-led picker, ASK-FIRST discipline, and
safe-pipeline guarantees. Triggers on: graphics, image, infographic, banner,
slide, diagram, logo, mockup, poster, generate an image, render, design a,
make a picture of, "remake this slide", visual asset.

- Entry: `graphics/SKILL.md`
- Style references: `graphics/examples/` (A–H reference PNGs)
- Style configs: `graphics/styles/`
- Prompt library: `graphics/prompts/`
- Helper code: `graphics/lib/`
- Brand kits: `graphics/brands/`

### `goal/`
Create, manage, and showcase goals on a visual board. Helper script
`scripts/goal.py` reads and writes goals; `showcase.html` renders the board.

- Entry: `goal/SKILL.md`
- Script: `goal/scripts/goal.py`
- Showcase: `goal/showcase.html`

### `kaizen/`
Establishes Kaizen as the working discipline — continuous, small,
process-oriented improvement applied to every artifact, every session, and
every decision. Load at session start alongside `anchor`. Re-read when
defaulting to big-bang rewrites, perfectionism, or polishing trivia.

- Entry: `kaizen/SKILL.md`

### `pre-build-sop/`
Forces real preparation before building anything. Activates on "build,"
"create," "make," "set up," "implement," "develop," "scaffold," "integrate,"
or any word that means producing code, files, schemas, pipelines, or systems.
Pairs with `qa-protocol` — `pre-build-sop` runs first, `qa-protocol` runs
last.

- Entry: `pre-build-sop/SKILL.md`

### `wrapup/`
End-of-session fidelity-first wrapup procedure. Captures what happened, reviews
it, drafts a session summary, runs a review pass (self-review or
Mixture-of-Experts Kaizen), and archives to user-configured destinations. Fully
user-agnostic — destinations, formats, and paths are defined in
`config/wrapup.config.json`, never hard-coded. Supports five destination types:
file, Notion, NotebookLM, Obsidian, and webhook. Includes a schema reference
(`templates/destinations.example.json`) and a four-line fidelity checklist.

- Entry: `wrapup/SKILL.md`
- Config: `wrapup/config/` (user creates `wrapup.config.json` during onboarding)
- Schema reference: `wrapup/templates/destinations.example.json`

### `moe-build-team/`
Mixture-of-Experts build team dispatch. Delegates build tasks across a panel of
specialist AI models for parallel execution, review, and quality gates.

- Entry: `moe-build-team/SKILL.md`

### `routing-matrix/`
Central skill routing matrix. Maps task types and content categories to the
appropriate skill and model, with fallback chains and escalation ladders.

- Entry: `routing-matrix/SKILL.md`

### `provision-project/`
Project folder provisioning. Sets up new project directories with governance
files (AGENTS.md, CLAUDE.md, Hard Rules), config templates, and directory
structure.

- Entry: `provision-project/SKILL.md`

### `provision-agent/`
Individual agent provisioning. Creates scoped agent identities with model
bindings, skill assignments, and platform-specific configuration.

- Entry: `provision-agent/SKILL.md`

### `provision-team/`
Team provisioning. Assembles a coordinated team of agents with defined roles,
handoff protocols, and shared governance context.

- Entry: `provision-team/SKILL.md`

### `hooks-guide/`
Hermes Agent pre-tool-use hooks reference. Authoritative guide for writing,
deploying, and debugging shell-script hooks that intercept tool calls.

- Entry: `hooks-guide/SKILL.md`

## Multi-Platform Install

### Automated (recommended)

```bash
python3 onboard.py
```

The script handles everything: platform detection, skill installation, key
configuration, and post-install verification.

### Manual install by platform

#### Claude Code

```bash
# Skills directory
cp -R brief-me         ~/.claude/skills/
cp -R graphics         ~/.claude/skills/
cp -R goal             ~/.claude/skills/
cp -R kaizen           ~/.claude/skills/
cp -R pre-build-sop    ~/.claude/skills/
cp -R wrapup           ~/.claude/skills/
cp -R moe-build-team   ~/.claude/skills/
cp -R routing-matrix   ~/.claude/skills/
cp -R provision-project ~/.claude/skills/
cp -R provision-agent  ~/.claude/skills/
cp -R provision-team   ~/.claude/skills/
cp -R hooks-guide      ~/.claude/skills/

# Set up your .env file
cp .env.example ~/.claude/.env
chmod 0600 ~/.claude/.env
# Edit ~/.claude/.env with your API keys
```

Restart Claude Code to pick up the new skills.

#### Hermes Agent

```bash
# Skills directory
cp -R brief-me         ~/.hermes/skills/
cp -R graphics         ~/.hermes/skills/
cp -R goal             ~/.hermes/skills/
cp -R kaizen           ~/.hermes/skills/
cp -R pre-build-sop    ~/.hermes/skills/
cp -R wrapup           ~/.hermes/skills/
cp -R moe-build-team   ~/.hermes/skills/
cp -R routing-matrix   ~/.hermes/skills/
cp -R provision-project ~/.hermes/skills/
cp -R provision-agent  ~/.hermes/skills/
cp -R provision-team   ~/.hermes/skills/
cp -R hooks-guide      ~/.hermes/skills/

# Set up your .env file
cp .env.example ~/.hermes/.env
chmod 0600 ~/.hermes/.env
# Edit ~/.hermes/.env with your API keys
```

#### OpenClaw

```bash
# Skills directory
cp -R brief-me         ~/.openclaw/skills/
cp -R graphics         ~/.openclaw/skills/
cp -R goal             ~/.openclaw/skills/
cp -R kaizen           ~/.openclaw/skills/
cp -R pre-build-sop    ~/.openclaw/skills/
cp -R wrapup           ~/.openclaw/skills/
cp -R moe-build-team   ~/.openclaw/skills/
cp -R routing-matrix   ~/.openclaw/skills/
cp -R provision-project ~/.openclaw/skills/
cp -R provision-agent  ~/.openclaw/skills/
cp -R provision-team   ~/.openclaw/skills/
cp -R hooks-guide      ~/.openclaw/skills/

# Set up your .env file
cp .env.example ~/.openclaw/.env
chmod 0600 ~/.openclaw/.env
# Edit ~/.openclaw/.env with your API keys
```

#### Codex

```bash
# Skills directory
cp -R brief-me         ~/.codex/skills/
cp -R graphics         ~/.codex/skills/
cp -R goal             ~/.codex/skills/
cp -R kaizen           ~/.codex/skills/
cp -R pre-build-sop    ~/.codex/skills/
cp -R wrapup           ~/.codex/skills/
cp -R moe-build-team   ~/.codex/skills/
cp -R routing-matrix   ~/.codex/skills/
cp -R provision-project ~/.codex/skills/
cp -R provision-agent  ~/.codex/skills/
cp -R provision-team   ~/.codex/skills/
cp -R hooks-guide      ~/.codex/skills/

# Set up your .env file
cp .env.example ~/.codex/.env
chmod 0600 ~/.codex/.env
```

#### Cursor

```bash
# Skills directory
cp -R brief-me         ~/.cursor/skills/
cp -R graphics         ~/.cursor/skills/
cp -R goal             ~/.cursor/skills/
cp -R kaizen           ~/.cursor/skills/
cp -R pre-build-sop    ~/.cursor/skills/
cp -R wrapup           ~/.cursor/skills/
cp -R moe-build-team   ~/.cursor/skills/
cp -R routing-matrix   ~/.cursor/skills/
cp -R provision-project ~/.cursor/skills/
cp -R provision-agent  ~/.cursor/skills/
cp -R provision-team   ~/.cursor/skills/
cp -R hooks-guide      ~/.cursor/skills/

# Set up your .env file
cp .env.example ~/.cursor/.env
chmod 0600 ~/.cursor/.env
```

#### Antigravity

```bash
# Skills directory
cp -R brief-me         ~/.antigravity/skills/
cp -R graphics         ~/.antigravity/skills/
cp -R goal             ~/.antigravity/skills/
cp -R kaizen           ~/.antigravity/skills/
cp -R pre-build-sop    ~/.antigravity/skills/
cp -R wrapup           ~/.antigravity/skills/
cp -R moe-build-team   ~/.antigravity/skills/
cp -R routing-matrix   ~/.antigravity/skills/
cp -R provision-project ~/.antigravity/skills/
cp -R provision-agent  ~/.antigravity/skills/
cp -R provision-team   ~/.antigravity/skills/
cp -R hooks-guide      ~/.antigravity/skills/

# Set up your .env file
cp .env.example ~/.antigravity/.env
chmod 0600 ~/.antigravity/.env
```

#### OpenCode

```bash
# Skills directory
cp -R brief-me         ~/.opencode/skills/
cp -R graphics         ~/.opencode/skills/
cp -R goal             ~/.opencode/skills/
cp -R kaizen           ~/.opencode/skills/
cp -R pre-build-sop    ~/.opencode/skills/
cp -R wrapup           ~/.opencode/skills/
cp -R moe-build-team   ~/.opencode/skills/
cp -R routing-matrix   ~/.opencode/skills/
cp -R provision-project ~/.opencode/skills/
cp -R provision-agent  ~/.opencode/skills/
cp -R provision-team   ~/.opencode/skills/
cp -R hooks-guide      ~/.opencode/skills/

# Set up your .env file
cp .env.example ~/.opencode/.env
chmod 0600 ~/.opencode/.env
```

### Onboarding flags

| Flag | Description |
|---|---|
| `--dry-run` | Print all planned changes without executing |
| `--non-interactive` | Skip interactive prompts, use detected defaults |
| `--force` | Overwrite existing keys in .env (default: skip) |
| `--verify-live` | Opt-in live API call verification (default: local checks only) |
| `--help` | Full usage documentation |
| `--version` | Show version number |

## Key Rotation Best Practices

1. **Rotate regularly** — API keys should be rotated every 90 days at minimum.
2. **One key per service** — don't reuse the same key across services.
3. **Use the `.env.example` template** — copy it to `.env` and fill in values.
4. **Never commit `.env`** — the `.gitignore` already excludes it.
5. **Set 0600 permissions** — `chmod 0600 ~/.claude/.env` (or equivalent for your platform).
6. **Use `onboard.py` for migration** — when rotating, the script detects existing keys and skips them by default (use `--force` to overwrite).
7. **Detect compromised keys** — if a key is compromised, rotate it at the provider immediately, then re-run `python3 onboard.py --force` to update your `.env`.

## Manual Uninstall

The onboarding script creates or modifies these files:

**Skills installed to:**
- `~/.claude/skills/` (Claude Code)
- `~/.hermes/skills/` (Hermes Agent)
- `~/.openclaw/skills/` (OpenClaw)
- `~/.codex/skills/` (Codex)
- `~/.cursor/skills/` (Cursor)
- `~/.antigravity/skills/` (Antigravity)
- `~/.opencode/skills/` (OpenCode)

**Config/env files created or modified:**
- `~/.claude/.env` — API keys for Claude Code
- `~/.hermes/.env` — API keys for Hermes Agent
- `~/.hermes/config.yaml` — Hermes configuration (skills_dir added)
- `~/.openclaw/.env` — API keys for OpenClaw
- `~/.codex/.env` — API keys for Codex
- `~/.cursor/.env` — API keys for Cursor
- `~/.antigravity/.env` — API keys for Antigravity
- `~/.opencode/.env` — API keys for OpenCode

**To uninstall:**

```bash
# Remove installed skills (repeat for each platform directory)
SKILLS="brief-me graphics goal kaizen pre-build-sop wrapup moe-build-team routing-matrix provision-project provision-agent provision-team hooks-guide"
for skill in $SKILLS; do
  rm -rf ~/.claude/skills/$skill
  rm -rf ~/.hermes/skills/$skill
  rm -rf ~/.openclaw/skills/$skill
  rm -rf ~/.codex/skills/$skill
  rm -rf ~/.cursor/skills/$skill
  rm -rf ~/.antigravity/skills/$skill
  rm -rf ~/.opencode/skills/$skill
done

# Remove .env files (contains secrets — be careful)
rm -f ~/.claude/.env ~/.hermes/.env ~/.openclaw/.env ~/.codex/.env ~/.cursor/.env ~/.antigravity/.env ~/.opencode/.env

# Remove Hermes config backup
rm -f ~/.hermes/config.yaml.bak
```

## Roadmap / Known Limitations

- **Uninstall subcommand** — `python3 onboard.py --uninstall` is deferred. Use the manual uninstall section above for now.
- **Drift detection** — detecting when installed skills have diverged from the repo is deferred. Re-run `python3 onboard.py` to re-install.
- **Live API verification** — the `--verify-live` flag is implemented but only checks key presence. Full API call verification requires platform-specific tooling.
- **Windows compatibility** — the script uses `pathlib.Path.home()` for cross-platform support, but file permissions (0600) may not work on Windows NTFS. The script gracefully handles this.
- **Symlink mode** — currently copies skill directories. A symlink mode (for development) is deferred.

## Notes

- These are private to the operator. Do not redistribute.
- Both skills assume the IncredAgents/Brain governance context. References to
  workspace-specific paths, Watchtower endpoints, and brand references may
  need to be adapted for other operators.
- `graphics/examples/` is intentionally large — the picker is example-led and
  needs the rendered PNGs to function.

— the operator
