# Style G — TECHNICAL DIAGRAM

## When to use

Quick polished concept diagrams via gpt-image-2 (Fal) — architecture maps, flowcharts, schematics. Production-ready PNG for slides, docs, and social media. Not editable, but fast.

| Need | Use Style G | Use NotebookLM editorial (Style A) or B/C/D |
|------|-------------|----------------|
| Quick concept diagram | YES | No — overkill |
| Polished infographic or workflow map | No | YES |
| Social media / YouTube thumbnail | YES | No |
| Relationship or strategy map | No | YES |
| Flowchart with < 8 nodes | YES | Either |
| System architecture overview | Either | YES (better for dense layouts) |
| Data-grounded visual from source content | No | YES |

**Rule of thumb:** "Make a quick diagram" → Style G. Workflow map / relationship diagram / polished infographic → Style A (NotebookLM) or B/C/D (gpt-image-2 editorial).

## Engine

**Model:** `openai/gpt-image-2` via Fal AI (sync API).

**Endpoint:** `https://fal.run/openai/gpt-image-2` — single POST returns image URL inline. No polling.

**Auth header:** `Authorization: Key $FAL_KEY` — Fal-specific, **NOT** `Bearer`.

**API key:** `FAL_KEY` in `~/.claude/.env`.

## Native dimensions

gpt-image-2 default `square_hd` = 1024×1024. For wider diagrams pass `landscape_4_3` (1536×1024) or custom `{"width": w, "height": h}` (multiples of 16, max edge 3840px). **Required upscale:** Stage 2 takes the base render to 2x via Fal `clarity-upscaler` (after the approval gate).

## Cost

- gpt-image-2 `medium` quality: ≈ $0.05 per image (default)
- gpt-image-2 `high` quality: ≈ $0.18 per image (when text labels need to be crisp)
- Stage 2 upscale (clarity-upscaler 2x): ≈ $0.02 per upscaled image

## Critical prompting rules

### Rule 1: Be extremely specific about layout
Do not say "make a flowchart." Say exactly what nodes exist, how they connect, what colors they are, and where they sit.

### Rule 2: Specify the visual style
Always include style keywords. The model needs to know you want a diagram, not a photo.

### Rule 3: Request clean text labels
Keep labels short (1–3 words per box) and explicitly request "clear, legible text labels." gpt-image-2 is the strongest model in class for in-image typography — short labels render reliably.

### Rule 4: Specify background
Always state "white background" or "light gray background" or "dark background" — otherwise you may get random scenic backgrounds.

## Prompt templates by diagram type

See `prompts/G-prompt-template.md` for the full verbatim templates. Five sub-templates:

- **Architecture diagram** — modern flat design, rounded rectangles, connecting arrows, pastel color scheme (blue / green / purple), drop shadow on each box.
- **Flowchart** — hand-drawn sketch style, rounded corners, soft pastel fills, decision diamonds with Yes / No paths, clean layout with even spacing.
- **Before/After comparison** — side-by-side, center divider line, pastel colors, subtle icons.
- **Layered system diagram** — N horizontal layers stacked vertically, vertical arrows connecting layers, distinct colored bands.
- **Process pipeline** — horizontal, modern flat illustration style, rounded boxes with icons (document / gear / code / chart), gradient arrows between steps.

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
  "prompt": "<technical-diagram prompt body — see prompts/G-prompt-template.md>",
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

## Style keywords that work well

Include 2–3 in every prompt:

| Style | Keywords |
|-------|----------|
| Clean/Professional | "clean diagram", "professional infographic", "minimal design" |
| Hand-drawn | "hand-drawn sketch style", "whiteboard style", "napkin sketch style" |
| Modern tech | "modern flat design", "tech diagram", "developer documentation style" |
| Warm/Friendly | "friendly illustration", "colorful infographic", "warm color palette" |
| Dark mode | "dark background", "dark theme", "neon accent colors on dark" |

## Color palette guidance

Explicitly request colors:

| Purpose | Good Request |
|---------|-------------|
| Multi-component | "pastel color scheme: blue, green, purple, orange" |
| Status-based | "green for success, red for error, yellow for warning, blue for info" |
| Layered | "each layer a different shade: light blue, medium blue, dark blue" |
| Branded | "corporate blue (#4a9eed) and gray (#868e96) color scheme" |

## Text in AI-generated images

gpt-image-2 is the strongest in-class model for in-image text, but text accuracy is still its narrowest constraint. Strategies:

1. **Keep labels to 1–3 words** — "API Gateway" not "RESTful API Gateway Service Layer".
2. **Use larger text** — request "large, bold text labels".
3. **Fewer labels is better** — 5–8 labeled nodes is the sweet spot.
4. **If text comes out garbled** — regenerate with simpler labels, or use the image as a base and add text overlays in a separate step.
5. **For text-heavy diagrams** — switch to Style A (NotebookLM) or B/C/D (gpt-image-2 editorial), which handle complex layouts better.

## Output

- **Native:** 1024×1024 (`square_hd`) or 1536×1024 (`landscape_4_3`).
- **Upscaled:** 2x via Fal clarity-upscaler (Stage 2, after approval).
- **Format:** PNG (raster, not editable).
- **Folder:** `<project>/output/graphics/run-<YYYY-MM-DD>_<label>/` (per pipeline_init).

## Post-generation workflow

1. **Review the generated image** — check text legibility and layout.
2. **If text is bad** → simplify labels and regenerate, or switch to Style A or B/C/D.
3. **If layout is good but text is off** → note to user that they can add clean text overlays in their presentation tool.
4. **Save the image** — automatically saved to `<project>/output/graphics/...` per the pipeline.
5. **For permanent storage** — copy to the project's `exports/` directory.

## Limitations

- **Not editable** — the output is a raster image, not a vector or JSON.
- **Text accuracy** — gpt-image-2 leads in-class for in-image text but can still garble longer labels.
- **Consistency** — generating two related diagrams may produce different visual styles. For matched series use Style E's reference-anchoring pattern.
- **Dense diagrams** — more than ~12 nodes becomes hard to arrange clearly.
- **Iteration** — each regeneration starts fresh; you cannot "add one more box".

For polished visuals with complex layouts, switch to Style A or B/C/D.

## Origin / Historical context

The original Style G recipe routed through a workspace `generate_image` tool that wrapped Gemini / Nano Banana — "production-ready PNG for slides, docs, and social media." Engine direction changed 2026-05-04: the user codified twice in the same day that gpt-image-2 (Fal) is the engine for all new image generation. The prompt templates carry over (the Gemini-era prompts work well on gpt-image-2 with no rewrite — gpt-image-2 actually produces cleaner labels).

## Source

Consolidated 2026-04-30 from `~/.claude/skills/ai-image-diagram/SKILL.md`. Engine corrected 2026-05-04 to gpt-image-2 (Fal) per the user's verbatim direction.

Created 2026-04-30. Engine corrected 2026-05-04.
