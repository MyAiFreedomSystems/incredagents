# Style C — WHEEL HUB-AND-SPOKE

## When to use

Sets of equal items, parallel concepts laid out radially. Six to ten segments around a central hub, each segment carrying a label and a short caption. Use when:

- The content is a set of peers — six pillars, eight steps, ten principles — where no item dominates and the relationship is "they all radiate from one center."
- The viewer should be able to read any segment first without losing the whole.
- The teaching is about coverage / completeness rather than sequence or hierarchy.

Do NOT use for: hierarchies (use Style D), strict sequence flows (use Style G), single-concept hero illustrations (use Style B).

## Engine

**Model:** `openai/gpt-image-2` via Fal AI (sync API).

**Endpoint:** `https://fal.run/openai/gpt-image-2` — single POST returns image URL inline. No polling.

**Auth header:** `Authorization: Key $FAL_KEY` — Fal-specific, **NOT** `Bearer`.

**API key:** `FAL_KEY` in `~/.claude/.env`.

## Native dimensions

gpt-image-2 default `square_hd` = 1024×1024. The wheel-and-spoke layout reads cleanest as a square — keep the default. **Required upscale:** Stage 2 takes 1024×1024 to 2048×2048 via Fal `clarity-upscaler` (after the approval gate).

## Cost

- gpt-image-2 `medium` quality: ≈ $0.05 per image (default for first pass)
- gpt-image-2 `high` quality: ≈ $0.18 per image (final-deliverable wheel where labels must be crisp)
- Stage 2 upscale (clarity-upscaler 2x): ≈ $0.02 per upscaled image

## Prompt template

See `prompts/C-prompt-template.md`. The structure follows the six-block pattern (STYLE / PALETTE / MOOD / LAYOUT / CONTENT / TEXT RULES). The LAYOUT block names:

- A central circular hub carrying the master label / title.
- N radial segments around the hub (6–10), each bordered with a thin charcoal hairline.
- Each segment contains: an icon (top), a short ALL-CAPS label, a 6–12 word caption, and one accent dot in the segment color.
- Decorative arc accents at the corners, parchment footer line with palette dots.

**Locked palette (same as Style A):** `#C0614A` rust, `#7D9B76` sage, `#8B7DA8` mauve, `#7088A0` steel. Background: `#F5EBD9` warm parchment. (For 6+ segments rotate through the four colors twice.)

**Anti-style:** watercolor, gouache, ink wash, painterly, brushy, 3D, CGI, photorealism, neon, fluorescent, oversaturation, Chinese characters, watermarks, logos, URLs.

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
  "prompt": "<wheel hub-and-spoke prompt body — see prompts/C-prompt-template.md>",
  "image_size": "square_hd",
  "quality": "high",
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

- **Native:** 1024×1024 (gpt-image-2 `square_hd`).
- **Upscaled:** 2048×2048 via Fal clarity-upscaler at 2x (Stage 2, after approval).
- **Format:** PNG.
- **Folder:** `<project>/output/graphics/run-<YYYY-MM-DD>_<label>/` (per pipeline_init).

## Notes

The wheel layout demands more text density than the card grid. Captions must be tighter (6–12 words, not 12–22) or the model truncates. If a segment's content cannot be expressed in 12 words, the content is hierarchical — switch to Style D. Use `quality: "high"` for any wheel that ships to clients; the small text in 6–10 segments is exactly the case where typography accuracy matters.

## Known failure modes

- **Spell numerals out (ONE, TWO, ..., TEN) when they appear in small editorial typography.** gpt-image-2 mangles small digits as `1.0`, `0.5`, etc. Codified 2026-05-04 from the Lead Boldly course-banner numeral-mangle bug. Use word forms in any small-typography slot.

## Origin / Historical context

The original Style C recipe routed through Nano Banana Pro (`gemini-3-pro-image-preview` via Gemini's v1beta REST endpoint), inheriting the pipeline from the Style A 99-module batch. Engine direction changed 2026-05-04: the user codified twice in the same day that gpt-image-2 (Fal) is the engine for all new image generation.

## Source

Consolidated 2026-04-30 from `~/.claude/skills/notebooklm-style-infographics/SKILL.md` (Ref_02 NotebookLM reference per the 2026-04-29 architecture brief). Engine corrected 2026-05-04 to gpt-image-2 (Fal) per the user's verbatim direction.

Created 2026-04-30. Engine corrected 2026-05-04.
