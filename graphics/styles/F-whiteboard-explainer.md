# Style F — WHITEBOARD EXPLAINER

## When to use

Single hand-drawn pencil-sketch explainer slide — the look used in modern AI-talks / workshop recordings: cream paper, sketchy black outlines, soft pastel pencil-shaded fills, hand-printed title in CAPS with a wobbly red-orange squiggle underline, a central illustrated diagram, and a right-column bullet list. One slide = one teaching idea.

- Single slide that **teaches one concept** with a sketchy diagram + bulleted takeaways.
- Source content is a structured idea: a process diagram, a contrast (X vs Y), a layered stack, a flow with named stages.
- You want **legible hand-printed text** (title + bullets + annotations) — gpt-image-2 is the right engine for that.
- You want a **conference-talk / workshop / sketchnote** feel, NOT polished editorial infographic.

Do NOT use for: series of 10+ on-brand cards (use Style A, cleaner / palette-locked / batch-friendly), photoreal or stylized art (use Flux or Imagen), long paragraphs of body text (gpt-image-2 handles short hand-printed labels well, prose poorly), any image where the bezel/screen-recording chrome should appear (this style produces slide content only, edge-to-edge).

## Engine

**Model:** gpt-image-2 (text-to-image), `openai/gpt-image-2` via Fal AI. Sync API.

**API key:** `FAL_KEY` in `~/.claude/.env`.

Auth header is `Authorization: Key {key}` — **not** `Bearer`. Fal-specific.

**Why gpt-image-2:** strongest in class for **legible text inside images**. The whole point of this style is hand-printed title + bullets + annotations.

## The locked style

Always-on. Do not change unless intentionally forking the skill.

| Element | Spec |
|---|---|
| Format | Single horizontal 16:9 image, edge-to-edge cream paper. NO black bezel, NO recording UI, NO webcam overlay. |
| Background | Warm off-white cream paper, subtle paper texture (`#F4EDE0`) |
| Linework | Loose hand-drawn pencil / black ink, slight wobble, visible imperfections, NOT vector-clean |
| Shading | Soft colored-pencil hatching and crayon fills; visible pencil texture |
| Title | Hand-printed chunky block CAPITALS in charcoal `#1F2024`, centered upper area, with double red-orange squiggle underline `#D9583E` |
| Diagram palette | `#B8D4E8` soft sky blue, `#F1C2A5` soft peach, `#F4DD9A` butter yellow, `#C5BED8` soft lavender — used as colored-pencil fills inside hand-drawn shapes |
| Annotations | Small hand-printed labels with thin curved hand-drawn arrows; arrowheads slightly wobbly |
| Right column | 3–4 stacked bullets, each prefixed with a solid `•`, hand-printed mixed case, ONE keyword per bullet underlined with a colored squiggle |
| Footer | One-line italic-ish hand-printed lowercase takeaway, centered along bottom |
| Anti-styles | NO clean vector, NO digital flat illustration, NO 3D, NO photoreal, NO neon, NO watercolor wash, NO Chinese/Japanese characters, NO logos, NO watermarks, NO URLs, NO extra random text |

## Prompt template

gpt-image-2 responds better to JSON than prose for multi-element scenes. Fill in the four content slots — `header_title`, `central_diagram`, `right_column_bullets`, `footer_caption` — and pass the whole JSON object as the `prompt` string.

See `prompts/F-prompt-template.md` for the full verbatim JSON template.

## How to call gpt-image-2

| Param | Value | Why |
|---|---|---|
| `quality` | `high` | Typography is the whole point. The $0.18 vs $0.05 saving is not worth the legibility risk. |
| `image_size` | `{"width": 2048, "height": 1152}` | True 16:9 at 2K-ish. Multiples of 16. ~2.36MP — within Fal limits. |
| `output_format` | `png` | |
| `num_images` | `1` (or up to `4` for variant picking) | |

### Bash recipe

```bash
set -a && source ~/.claude/.env && set +a
source ~/.claude/skills/image-pipeline/lib/safe-image.sh

PROJECT="<project-dir>"
SKILL="graphics"
LABEL="<short-slug>"
RUN_DIR=$(pipeline_init "$PROJECT" "$SKILL" "$LABEL")

# Build the prompt JSON in a temp file (multi-line strings are painful inline)
cat > "$RUN_DIR/whiteboard_prompt.json" << 'PROMPTJSON'
{ ... full JSON prompt object as a string ... }
PROMPTJSON

# Wrap that prompt JSON inside the gpt-image-2 request body
python3 -c "
import json, sys
prompt = open('$RUN_DIR/whiteboard_prompt.json').read()
body = {
    'prompt': prompt,
    'image_size': {'width': 2048, 'height': 1152},
    'quality': 'high',
    'num_images': 1,
    'output_format': 'png'
}
json.dump(body, sys.stdout)
" > "$RUN_DIR/prompt.json"

curl -s -X POST "https://fal.run/openai/gpt-image-2" \
  -H "Authorization: Key $FAL_KEY" \
  -H "Content-Type: application/json" \
  -d @"$RUN_DIR/prompt.json" > "$RUN_DIR/response.json"

URL=$(python3 -c "import json,sys; print(json.load(open('$RUN_DIR/response.json'))['images'][0]['url'])")
safe_download_image "$URL" "$RUN_DIR/${LABEL}.png" || { echo "DOWNLOAD FAILED"; exit 1; }
pipeline_publish "$PROJECT" "$SKILL"
```

## Output

- **Dimensions:** 2048×1152 (true 16:9 at 2K-ish, multiples of 16, ~2.36MP within Fal limits).
- **Format:** PNG.
- **Folder:** `<project>/output/graphics/run-<YYYY-MM-DD>_<label>/` (per pipeline_init).

## Cost

- High quality, 2048×1152, 1 image: ~$0.18 per render
- Three-slide batch: ~$0.54
- Iteration burst of 5: ~$0.90

Within "iterate cheap tasks without asking" budget.

## Failure modes

1. **Pencil texture comes out too clean** — gpt-image-2 leans cleaner-than-sketch. If iterations do not get the loose hand-drawn feel, lean harder into the prompt's hand-drawn / sketchy / pencil-texture clauses and add explicit "visible imperfections" + "loose wobble" qualifiers. (Historical fallback to Nano Banana Pro is no longer available — Gemini direct API is deprecated workspace-wide as of 2026-05-04.)
2. **Title or labels rendered with typos** — quote every literal word in the prompt, list multi-line text as `Line 1: "X" Line 2: "Y"`, and re-roll if a typo appears (gpt-image-2's text accuracy is high but not perfect).
3. **Black bezel or webcam circle appears** — explicitly named in the anti-style block. If it still shows up, repeat the anti-style clause inside `format` AND `style_anti`.
4. **Palette drift** — if everything turns peach or everything turns blue, repeat the four hex values in EACH labeled shape's description rather than only at the palette block.
5. **Right-column bullets disappear or run off the page** — keep each bullet to ≤ 6 words, force a clear vertical stack, and explicitly name the right-column position.

## Source

Consolidated 2026-04-30 from `~/.claude/skills/whiteboard-explainer-slide/SKILL.md`. Built 2026-04-26 from screenshots of a workshop recording (cream paper, hand-drawn diagrams, FILE HANDOFF / CONTEXT: FORK / 3 LAYERS OF SKILL CHAINING). The recording's black bezel and webcam overlay are screen-capture chrome — explicitly excluded from the locked style.

Created 2026-04-30
