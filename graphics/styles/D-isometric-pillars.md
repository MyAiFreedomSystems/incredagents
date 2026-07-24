# Style D — ISOMETRIC PILLARS

## When to use

Hierarchies, layered architectures, tech-stack visualizations rendered as isometric 3D blocks stacked or arranged in pillars. Use when:

- Content has a clear vertical hierarchy (foundation → middle layers → top).
- The viewer should perceive layered depth (e.g. infrastructure under platform under product).
- The teaching is about what sits on top of what.

Do NOT use for: parallel sets of equal items (use Style C), single-concept hero (use Style B), hand-drawn whiteboard feel (use Style F).

## Engine

**Model:** `openai/gpt-image-2` via Fal AI (sync API).

**Endpoint:** `https://fal.run/openai/gpt-image-2` — single POST returns image URL inline. No polling.

**Auth header:** `Authorization: Key $FAL_KEY` — Fal-specific, **NOT** `Bearer`.

**API key:** `FAL_KEY` in `~/.claude/.env`.

## Native dimensions

gpt-image-2 default `square_hd` = 1024×1024. For wider isometric layouts (tall pillars side by side), pass `{"width": 1536, "height": 1024}` (`landscape_4_3`) or a custom landscape size — multiples of 16, max edge 3840px. **Required upscale:** Stage 2 takes the base render to 2x or 4x via Fal `clarity-upscaler` (after the approval gate).

## Cost

- gpt-image-2 `medium` quality: ≈ $0.05 per image (default)
- gpt-image-2 `high` quality: ≈ $0.18 per image (final deliverables, label-heavy stacks)
- Stage 2 upscale (clarity-upscaler 2x): ≈ $0.02 per upscaled image

## Prompt template

See `prompts/D-prompt-template.md`. The LAYOUT block names:

- 2–4 isometric pillars (3D block stacks) sitting on a parchment ground plane.
- Each pillar built from 3–5 stacked blocks bottom-to-top.
- Each block is a flat-colored isometric cube with a thin charcoal outline, an icon embedded in the front face, an ALL-CAPS label running across the top face, and a caption to the right of the pillar.
- Pillar headers above each pillar.
- A title banner across the top of the parchment, a teaching subtitle below the pillars.

**Locked palette (same as Style A):** `#C0614A` rust, `#7D9B76` sage, `#8B7DA8` mauve, `#7088A0` steel. Background: `#F5EBD9` warm parchment.

**Anti-style:** watercolor, painterly, photoreal, glossy 3D render (the model should produce flat isometric, not photorealistic 3D), neon, fluorescent, Chinese characters, watermarks, logos, URLs.

## Bash recipe

```bash
set -a && source ~/.claude/.env && set +a
source ~/.claude/skills/graphics/lib/safe-image.sh

PROJECT="<project-dir>"
SKILL="graphics"
LABEL="<short-slug>"
RUN_DIR=$(pipeline_init "$PROJECT" "$SKILL" "$LABEL")

cat > "$RUN_DIR/prompt.json" << 'EOF'
{
  "prompt": "<isometric-pillars prompt body — see prompts/D-prompt-template.md>",
  "image_size": "landscape_4_3",
  "quality": "medium",
  "num_images": 1,
  "output_format": "png"
}
EOF

curl -s -X POST "https://fal.run/openai/gpt-image-2" \
  -H "Authorization: Key $FAL_KEY" -H "Content-Type: application/json" \
  -d @"$RUN_DIR/prompt.json" > "$RUN_DIR/response.json"

URL=$(python3 -c "import json,sys; print(json.load(open('$RUN_DIR/response.json'))['images'][0]['url'])")
safe_download_image "$URL" "$RUN_DIR/${LABEL}.png" || { echo "DOWNLOAD FAILED"; exit 1; }
```

## Output

- **Native:** 1024×1024 (`square_hd`) or 1536×1024 (`landscape_4_3`).
- **Upscaled:** 2x or 4x via Fal clarity-upscaler (Stage 2, after approval).
- **Format:** PNG.
- **Folder:** `<project>/output/graphics/run-<YYYY-MM-DD>_<label>/` (per pipeline_init).

## Notes

Isometric is the one place inside the NotebookLM editorial language where flat-3D is okay — the brief explicitly carves out "flat isometric" from the broader anti-3D rule. Keep the anti-photoreal clauses intact; the goal is the editorial-illustrator-drew-isometric look, not Maya rendering.

## Known failure modes

- **Spell numerals out (ONE, TWO, ..., TEN) when they appear in small editorial typography.** gpt-image-2 mangles small digits as `1.0`, `0.5`, etc. Codified 2026-05-04 from the Lead Boldly course-banner numeral-mangle bug. Use word forms in any small-typography slot.

## Origin / Historical context

The original Style D recipe routed through Nano Banana Pro (`gemini-3-pro-image-preview` via Gemini's v1beta REST endpoint), inheriting the pipeline from the Style A 99-module batch. Engine direction changed 2026-05-04: the user codified twice in the same day that gpt-image-2 (Fal) is the engine for all new image generation.

## Source

Consolidated 2026-04-30 from `~/.claude/skills/notebooklm-style-infographics/SKILL.md` (Ref_03 NotebookLM reference per the 2026-04-29 architecture brief). Engine corrected 2026-05-04 to gpt-image-2 (Fal) per the user's verbatim direction.

Created 2026-04-30. Engine corrected 2026-05-04.
