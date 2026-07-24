# Style A — Classic NotebookLM Infographic — CANONICAL PROMPT (2026-04-30)

The ONE NotebookLM-bound style. Every other style runs through gpt-image-2.

## Engine
NotebookLM via the `notebooklm` CLI. NOT gpt-image-2.

## Source-content recipe that produced the canonical 2026-04-30 example
Use a 5-card structured description as a SECOND source so NotebookLM picks the card-grid layout it does best.

```
The /graphics skill — five capabilities, presented as five cards:

CARD 1 — DECISION TREE: Eight curated styles, A through H. One question opens the picker.
CARD 2 — ASK FIRST: Four short questions before any image generation. Type, reference, color/vibrancy, anti-style.
CARD 3 — EXAMPLE BRIEF: Static picker that opens in your browser. Same examples every time.
CARD 4 — SAFE PIPELINE: Byte-level integrity, project folder convention, iPhone gallery via iCloud.
CARD 5 — CONSOLIDATED: Replaces ten older skills. One entry point. Recipes preserved verbatim.
```

## Generation workflow

```bash
~/.local/bin/notebooklm list --json 2>&1 | head -3 || bash ~/.claude/skills/notebooklm-auth-recovery/recover.sh
NB=$(~/.local/bin/notebooklm create "graphics-A-example" --json | python3 -c "import sys,json; print(json.load(sys.stdin)['notebook']['id'])")
~/.local/bin/notebooklm source add --notebook "$NB" "$(cat ~/.claude/skills/graphics/SKILL.md)"
~/.local/bin/notebooklm source add --notebook "$NB" "$STRUCTURED_5CARD_TEXT"
~/.local/bin/notebooklm use "$NB"
~/.local/bin/notebooklm generate infographic
ARTIFACT_ID=$(~/.local/bin/notebooklm artifact list --notebook "$NB" --json | jq -r '.[0].id')
~/.local/bin/notebooklm artifact wait "$ARTIFACT_ID" --timeout 300
~/.local/bin/notebooklm download infographic <out-path> --artifact "$ARTIFACT_ID" --notebook "$NB"
```

## Output dimensions
NotebookLM produces 2752 × 1536 (16:9). The example at `~/.claude/skills/graphics/examples/A-example.png` is the canonical reference.

## When to use Style A
When the user explicitly wants the auto-generated NotebookLM editorial look. For everything else, B-H via gpt-image-2.

Created 2026-04-30. Replaces prior templated draft with the actual canonical recipe.
