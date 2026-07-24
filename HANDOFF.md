# HANDOFF — IncrediMem build (for the next agent)

You are taking over from a Claude Code session () on branch
`claude/hybrid-memory-system-gg927s`. Read this whole file before touching
anything. Then verify the state yourself (§5) — trust the tests, not this
document.

## 1. The mission and its spirit

the user (the owner) is building **IncrediMem**: a chained, multi-substrate
memory system for AI coding agents — platform-agnostic (Mac/Win/Linux),
model-agnostic (MCP), deployment-agnostic (local/cloud/hybrid). The spirit,
in their words: the most powerful agentic brain — human-like memory with
different "cell types" for different memory kinds, so agents stop wasting
their time re-asking and diverging. It is a sibling product of **IncredAgents**
(incredagents.com). Her plan: many
skills + personality profiles = custom agents; IncrediMem is the shared
brain that makes any coding agent better.

## 2. What exists and is DONE (all pushed to this branch)

- `hybrid-memory-system/` — research skill: tier architecture + an
  adversarially verified evidence base (RESEARCH.md, : versions,
  breaking changes, CVEs, known bugs, prior art). **Owner said do not touch
  this directory.**
- `memory-routing-matrix/` — the routing matrices (store by content type,
  retrieve by task type) + Pydantic/SQL schemas.
- `incredimem/` — the product. Onboarding (`onboarding/onboard.py`,
  stdlib-only: interviews + auto-detects, writes profile INTO skill files
  via INCREDIMEM:PROFILE marker blocks; `--set`, `--doctor`, `--show`),
  docs (HUMANS/AGENTS/MODELS/BEST-PRACTICES/ARCHITECTURE), combined skill
  (`skills/incredimem/SKILL.md`), landing site (`site/index.html`, Incred
  family brand, mascot inlined as data URI).
- **The machinery** (the important part):
  - `server/mcp_server.py` — pure-stdlib MCP server (JSON-RPC/stdio), 10
    tools; routing chains, per-hop budgets, auto-consolidation, outbox, and
    routing-log are ENFORCED in code (`core/router.py`, `core/substrates.py`,
    `core/db.py` — one SQLite/WAL db, embedded FTS5 tiers, works with zero
    services).
  - `indexer/index_repo.py` — tree-sitter (py/js/ts) + ast fallback code
    index; this repo: 429 symbols, 3,470 refs, zero LLM.
  - `core/backfill.py` — manifest-journaled resumable ingestion.
  - `core/personas.py` + `personas/personas.example.json` — custom agents
    as named slices of the shared brain (episodic scoping).
  - `metrics/tax_report.py` — context-tax report (consolidation wins,
    tokens avoided).
  - `tests/run_tests.py` — 14/14 passing, incl. MCP end-to-end over stdio.
  - `shakeout/run_shakeout.py` + `RESULTS.md` — 5/5: kill -9 mid-backfill
    ×2 → zero loss/dupes; SIGKILL write storm → integrity ok; 4 concurrent
    writers exact; 50k episodes recall p95 63ms; 500-row outbox full replay.
  - `VALIDATION.md` — the evidence ledger, including what is NOT validated.

## 3. Open work, in priority order

1. **Wire real service adapters** behind the existing contracts in
   `core/substrates.py` (replace `ServiceStub`): Graphiti MCP (HTTP,
   default FalkorDB backend), Cognee (+ community FalkorDB hybrid adapter),
   Supabase/Pinecone for the cloud bridge (`scope=shared` episodes mirror;
   distilled summaries embed). Contract: `write(rec) -> id` (raise
   SubstrateDown on failure) and `search(query, limit, persona) -> [dict]`.
   The router already handles outbox/degradation — adapters stay thin.
2. **Docker-host shakeout** (test plan at bottom of `shakeout/RESULTS.md`):
   FalkorDB co-tenancy (Graphiti + Cognee, distinct graph names, watch
   Graphiti issue #1325), TIMEOUT=1000ms kill behavior (#1826), container
   restart persistence with/without volume. Append results to RESULTS.md.
3. **Local↔cloud bridge job** — the sync worker that mirrors `scope=shared`
   episodes to Supabase and distilled summaries to Pinecone. Narrow and
   explicit; nothing else crosses.
4. **Embedding upgrade path** — embedded semantic tier is BM25 (honest
   label: semantic-lite). Optional local-embeddings hop (e.g. Ollama
   nomic-embed-text) before/instead of Cognee. Respect the marriage rule
   (embedder ↔ index; re-embed on change) — see docs/MODELS.md §4.
5. **Onboarding polish** — persona creation during onboarding; wire
   INCREDIMEM_INBOX from profile vault_inbox automatically when generating
   MCP registration snippets.
6. Site is handled by the owner via Claude Design — **don't redesign it**;
   `site/DESIGN-BRIEF.md` documents the brand system if asked.

## 4. Decisions already made (don't relitigate)

- Name: **IncrediMem** (repo is still IncredAgents-Skills; renaming the repo is
  the owner's call). Marker blocks: `INCREDIMEM:PROFILE`.
- Embedded-first: the brain must work with ZERO services installed;
  services are upgrades, not requirements. This is deliberate product
  strategy, not a shortcut.
- Roles-not-brands: every substrate is a swappable contract.
- One primary home per fact; consolidation and the shared-scope bridge are
  the only replication paths. Corrections supersede, never overwrite.
- The vault (Obsidian) is the HUMAN's memory: agents get pointer/exemplar
  access + a propose-to-inbox path only. Never bulk-read/index/embed it.
- Semantic tier is shared across personas BY DESIGN (house knowledge);
  isolation applies to episodic memory.
- Pin `graphiti-core>=0.28.2` (Cypher-injection CVE) whenever wiring
  Graphiti. Raise FalkorDB TIMEOUT before backfills. Volumes always.

## 5. Verify before you build (do this first)

```bash
git fetch origin claude/hybrid-memory-system-gg927s && git checkout claude/hybrid-memory-system-gg927s
python3 incredimem/tests/run_tests.py          # expect 14/14 OK
python3 incredimem/shakeout/run_shakeout.py    # expect 5/5 (writes RESULTS.md)
python3 incredimem/onboarding/onboard.py --yes # generates profile on THIS machine
```

## 6. Working with the owner (read carefully — this is load-bearing)

- They uses **the user's voice dictation tool** voice dictation: 
  ("scale" = "skill", "Cogni/Cognabac" = "Cognee", "graffiti" = "Graphiti",
  product names may arrive slightly mangled. Interpret by context; confirm
  only when genuinely ambiguous.
- **Research before asserting.** Her standing complaint is agents arguing
  from stale training data. Verify current versions/APIs from primary
  sources before recommending anything (see `pre-build-sop/` skill in this
  repo — they built it for exactly this).
- Ask "what is the priority?" framing; propose a ranked recommendation, not
  a menu. When they says "go", go — don't check back per-step; show finished,
  validated work.
- **Validate everything you claim.** They asked for work to be checked; the
  VALIDATION.md pattern (executed evidence + honest not-tested ledger) is
  the expected standard.
- Don't start builds they didn't ask for; when they's thinking out loud,
  give assessment first.
- Her agents ecosystem: the agent platforms; cloud agents
  use cloud services. They had Cognee ingesting conversation archives
  on an external drive, and prior graph database installs —
  treat any assumptions about their installed versions as stale; re-detect.

## 6b. THE RESEARCH IS ALREADY DONE — do not redo it

Before any web research, read these two files:

- `hybrid-memory-system/RESEARCH.md` — synthesized verified findings with
  citations (versions, backends, CVEs, failure modes, prior art).
- `hybrid-memory-system/research/deep-research-.json` — the RAW
  output of the verification pass (every confirmed finding with evidence
  quotes and sources, the 3 refuted claims so you don't repeat them, the
  coverage gaps, and the open questions).

Only research things that (a) postdate  — new releases of
cognee/graphiti-core/Graphiti-MCP/FalkorDB — or (b) appear in the
open-questions list. Everything else is already verified; re-deriving it
wastes the owner's money and time, which is their #1 complaint about agents.

## 7. Session context that produced this

Deep-research pass (107 agents, 22 verified claims, 3 refuted) grounded the
architecture; the composition (Obsidian + Graphiti + Cognee tiered, MCP
spine) appears novel — closest prior art: MegaMem (Obsidian↔Graphiti),
LAXIMA writeup (Obsidian+Cognee), Letta's tool-based routing pattern, arXiv
2605.08538 / 2605.03675. Citations live in
`hybrid-memory-system/RESEARCH.md`. Open research questions are listed at
the bottom of that file; co-tenancy and framework checkpoint semantics
remain the two live risks.
