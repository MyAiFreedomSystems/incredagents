# Style B — CENTRAL METAPHOR ⚠

> ⚠ **Prompt repair pending.** Style B is the single-hero-illustration variant of the NotebookLM editorial language. The base prompt is documented; the post-Cycle-0 voice corrections (forbidden-word list, layout polish) have not yet been merged into a clean B-only template. Track the repair in this skill's TODO; until then, generate with caution and review the output before showing the user.

## When to use

Single-concept narrative hero illustration via gpt-image-2 (Fal). Use when ONE big idea carries the whole image — a lesson where the metaphor is the point, a chapter cover, a quote-card style asset where the visual is the literal subject of the teaching.

Do NOT use for: multi-card teaching breakdowns (use Style A — NotebookLM-rendered card grid), parallel sets of items (use Style C), hierarchies (use Style D).

## Engine

**Model:** `openai/gpt-image-2` via Fal AI (sync API).

**Endpoint:** `https://fal.run/openai/gpt-image-2` — single POST returns image URL inline. No polling.

**Auth header:** `Authorization: Key $FAL_KEY` — Fal-specific, **NOT** `Bearer`.

**API key:** `FAL_KEY` in `~/.claude/.env`.

## Native dimensions

gpt-image-2 produces 1024×1024 by default (`square_hd` preset). For arbitrary aspect ratios, pass `{"width": <w>, "height": <h>}` — multiples of 16, max edge 3840px, total pixels 655K–8.3M, aspect ratio ≤ 3:1.

**Required upscale:** Stage 2 of the global pipeline takes the 1024×1024 base render to 2048×2048 (or 4096×4096 at scale=4) via Fal's `clarity-upscaler`. Approval gate fires before upscale.

## Cost

- gpt-image-2 `medium` quality: ≈ $0.05 per image (default)
- gpt-image-2 `high` quality: ≈ $0.18 per image (typography or fine detail)
- Stage 2 upscale (clarity-upscaler 2x): ≈ $0.02 per upscaled image

## Prompt template

See `prompts/B-prompt-template.md`. The structure follows the same six-block pattern as Style A (STYLE / PALETTE / MOOD / LAYOUT / CONTENT / TEXT RULES) but the LAYOUT block names a single hero illustration centered on the parchment with the title above and a one-line teaching caption below.

**Locked palette (same as Style A):** `#C0614A` rust, `#7D9B76` sage, `#8B7DA8` mauve, `#7088A0` steel. Background: `#F5EBD9` warm parchment.

**Anti-style (same as Style A):** watercolor, gouache, ink wash, painterly, brushy, 3D, CGI, photorealism, neon, fluorescent, oversaturation, Chinese characters, watermarks, logos, URLs.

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
  "prompt": "<central-metaphor prompt body — see prompts/B-prompt-template.md>",
  "image_size": "square_hd",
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

# STAGE 1 done. Approval gate fires here. Wait for the user before upscale.
# After approval:
# ~/.claude/skills/graphics/lib/upscale.sh "$RUN_DIR/${LABEL}.png" "$RUN_DIR/${LABEL}-2k.png" 2
```

## Output

- **Native:** 1024×1024 (gpt-image-2 `square_hd` default).
- **Upscaled:** 2048×2048 via Fal clarity-upscaler at 2x (Stage 2, after approval).
- **Format:** PNG.
- **Folder:** `<project>/output/graphics/run-<YYYY-MM-DD>_<label>/` (per pipeline_init).

## Known issues

The single-hero variant tends to drift toward decorative-only output without enough teaching information. Style A's polish + NotebookLM render anchors meaning through the labeled cards; Style B has no card array to anchor against. Until the prompt repair lands, use Style A for any teaching content where the meaning matters.

## Known failure modes

- **Spell numerals out (ONE, TWO, ..., TEN) when they appear in small editorial typography.** gpt-image-2 mangles small digits as `1.0`, `0.5`, etc. Codified 2026-05-04 from the Lead Boldly course-banner numeral-mangle bug. Use word forms in any small-typography slot.

## Origin / Historical context

The original Style B recipe routed through Nano Banana Pro (`gemini-3-pro-image-preview` via Gemini's v1beta REST endpoint), inheriting the pipeline from the Style A 99-module batch. Engine direction changed 2026-05-04: the user codified twice in the same day that gpt-image-2 (Fal) is the engine for all new image generation, with NotebookLM reserved for Style A only. The Gemini-era Style B prompt assets in `prompts/B-prompt-template.md` carry over as the prompt body — only the engine/endpoint/auth changed.

## Source

Consolidated 2026-04-30 from `~/.claude/skills/notebooklm-style-infographics/SKILL.md` (referenced in the architecture brief at `briefings/2026-04-29_infographic-skill-consolidation.html` as Ref_01 with prompt-repair flag). Engine corrected 2026-05-04 to gpt-image-2 (Fal) per the user's verbatim direction.

Created 2026-04-30. Engine corrected 2026-05-04.
