# Style E — COURSE BANNER

## When to use

Illustrated horizontal course banner where locked brand gradients and hex values MUST render exactly and the illustration style stays coherent across 10+ banners. Use this for:

- A series of 10+ banners in a matching illustrated style.
- Brand gradients with specific locked hex values.
- Soft-edged styles: editorial illustration, children's-book botanical, ink wash.
- Course thumbnails, Skool lesson banners, membership community headers.

Do NOT use for: single one-off images (use Style H or G), photographic output (use a photoreal model), hard-edged vector / sticker style (the chroma-key recipe in Philschmid's sticker tutorial is simpler and faster), cases where brand gradient is not a locked hex value (skip the composite step and let gpt-image-2 render the full banner).

## Engine

**Model:** `openai/gpt-image-2` via Fal AI (sync API).

**Endpoint:** `https://fal.run/openai/gpt-image-2` — single POST returns image URL inline. No polling.

**Auth header:** `Authorization: Key $FAL_KEY` — Fal-specific, **NOT** `Bearer`.

**API key:** `FAL_KEY` in `~/.claude/.env` per nucleus governance Section 17.

**Method:** PIL-built brand gradient + gpt-image-2 illustration. The model never touches the gradient. The illustration is rendered on a known-color background (or via Fal's background-removal chain if alpha is needed) and composited onto the PIL gradient.

## Native dimensions

gpt-image-2 supports landscape via the `landscape_16_9` preset (1088×608) or — preferred for Skool 1280×720 — pass `{"width": 1280, "height": 720}` directly. Both dimensions must be multiples of 16; 1280×720 satisfies that. **No crop needed for 16:9** — Fal's gpt-image-2 endpoint accepts custom 16:9 dimensions natively.

For higher base resolution at the same 16:9 aspect, pass `{"width": 1920, "height": 1088}` (1088 is the closest multiple-of-16 to 1080) and crop the bottom 8 px in PIL during compositing.

## Cost

- gpt-image-2 `medium` quality: ≈ $0.05 per image
- gpt-image-2 `high` quality: ≈ $0.18 per image (recommended for client-facing banner batches)
- Fal background-removal pass (if alpha is needed): `fal-ai/imageutils/rembg` or `fal-ai/birefnet` — pennies per image
- Stage 2 upscale (clarity-upscaler 2x): ≈ $0.02 per upscaled image
- For 33 banners × `high` quality: ≈ $5.94 generate + $0.66 upscale = **~$6.60** all-in

## Pipeline (four steps + global Stages 2 and 3)

### Step A — Build the gradient canvas in PIL — the model never touches it

The model cannot reliably render locked hex gradients. The gradient lives in deterministic Python code.

Use `numpy` for a vectorized 140° linear gradient matching CSS `linear-gradient(140deg, stop_a 0%, stop_b 100%)`:

```python
import math, numpy as np
from PIL import Image

def make_gradient_140deg(W, H, stop_a, stop_b):
    rad = math.radians(140)
    dx, dy = math.sin(rad), -math.cos(rad)  # CSS 140deg → down-right
    xs, ys = np.meshgrid(np.arange(W), np.arange(H))
    proj = xs * dx + ys * dy
    t = (proj - proj.min()) / (proj.max() - proj.min())
    a = np.array(stop_a, dtype=np.float32)
    b = np.array(stop_b, dtype=np.float32)
    out = (a + (b - a) * t[..., None]).clip(0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGB")
```

**Do not** build the gradient by prompting the model to include it.

### Step B — Generate the illustration via gpt-image-2

Two viable patterns. Pick by what the destination needs.

**Pattern B1 — Direct full-banner generation (simplest).** When you can describe the whole banner including the gradient backdrop in one prompt and accept that the model will render its own gradient (less locked, but visually coherent), call gpt-image-2 with the full scene description. Skip Steps A, C, D. Cost: 1 generation per banner.

**Pattern B2 — Illustration on known background, composited later (locked-gradient).** Generate the illustration on a flat known-color background (white or a brand-neutral). Then either:

- **B2a (cheap, no alpha).** Use `output_format: "png"` and ask the model for the illustration on a flat `#FFFFFF` background with `EXACTLY hex color #FFFFFF` qualifier and a 2-pixel white margin. Composite the result onto the PIL gradient using PIL's `Image.composite` with a white-key mask (or accept the white surround as a soft boundary).
- **B2b (clean alpha).** Generate as in B2a, then chain through Fal's background remover (`fal-ai/imageutils/rembg` or `fal-ai/birefnet`) to produce a clean RGBA. Then `canvas.alpha_composite(rgba)`. This is the cleanest path when the destination is a deeply branded gradient that must read flawlessly behind soft illustration edges.

Critical pieces of the prompt regardless of pattern:

- **Never** use the word "transparent" — the model paints a literal checkerboard pattern.
- Forbid pure white areas in the illustration itself when using B2 (prevents subject from merging with bg).
- `"No text. No letters. No words. No watermarks."` — these artifacts appear otherwise.
- Describe the style explicitly (e.g. "muted, dusty, soft editorial illustration" or "vibrant friendly children's-book botanical") to counter the model's defaults.

### Step C — Background removal (only for Pattern B2b)

Pass the gpt-image-2 output URL straight to Fal's rembg or birefnet endpoint. Returns a public RGBA URL. Save through the safe-image pipeline.

### Step D — Composite onto the PIL gradient

```python
canvas = make_gradient_140deg(W, H, stop_a, stop_b).convert("RGBA")
illust = Image.open(illustration_path).convert("RGBA")
illust_fit = illust.resize(canvas.size, Image.LANCZOS)
canvas.alpha_composite(illust_fit)
canvas.convert("RGB").save(f"{banner_id}.png")
```

Add decorative overlays (circles, frames, vignettes) as a post-pass in PIL. Do NOT ask the model to add them — they drift between banners.

### Stage 2 — Upscale (after approval gate) — USE TEXT-SAFE MODE

```bash
~/.claude/skills/graphics/lib/upscale.sh banner.png banner-upscaled.png 4 --mode text-safe
```

**Upscale mode for course banners with the brand wordmark — text-safe is mandatory.** The course banner ships with the brand wordmark composited in the top-left corner. The clarity-upscaler in `detail-strong` mode reinterprets small letters as imagery — on 2026-05-04 a Lead Boldly run came back with the wordmark mangled to "Exomple Brond". Always pass `--mode text-safe` for this style. The text-safe params (creativity 0.25, resemblance 0.75, steps 35, factor 4) cost the same ~$0.04 per image and preserve every character on the wordmark.

`--mode detail-strong` is reserved for /graphics output that has NO small text and NO logos. Course banners always have both. Default mode for this style is text-safe; do not override without explicit approval from the user.

### Stage 3 — Web-optimize

**Default for course banners is 1000 px wide.** This is preset 1 of `~/.claude/skills/graphics/lib/ask-dimensions.sh` (Skool module banner, web-optimized) and matches the current Skool ship size for module banners. The /graphics ASK FIRST workflow asks the user for dimensions at question 2 BEFORE generation; the user's answer determines the value passed here.

```bash
# Default Skool ship size (1000 x 558, web-optimized JPG):
~/.claude/skills/graphics/lib/web-optimize.sh banner-upscaled.png 1000 jpeg
```

If the user picks a different preset at question 2, use the corresponding max-long-edge:

| User picks | Max long edge | Format |
|---|---|---|
| 1 — Skool module banner (default) | 1000 | jpeg or webp |
| 2 — Open Graph / social preview | 1200 | jpeg |
| 3 — YouTube thumbnail | 1280 | jpeg |
| 4 — YouTube channel banner | 2560 | jpeg |
| 7 — LinkedIn post | 1200 | jpeg |
| 8 — Print / hi-res deck | 4096 (or skip web-optimize) | png |

For the 10-banner Lead Boldly batch on 2026-05-04 the user picked 1000 px wide; the ship folder `Graphic Generator/output/_LEAD-BOLDLY-BATCH-FINAL/` holds 1000 x 558 JPGs averaging ~150 KB each.

## Consistency across a 10+ banner series

gpt-image-2 has the same architectural reality as the prior model: no diffusion seed. Ranked consistency tactics:

1. **Reference-image anchoring via the edit endpoint.** Generate banner #1, get user approval, then call `https://fal.run/openai/gpt-image-2/edit` with banner #1 as `image_urls` for subsequent banners. Append to the prompt: *"Maintain the exact illustration style, linework quality, palette, shading technique, and compositional language of the reference image. The style must feel like the same illustrator drew every banner in this series."*
2. **Lock the boilerplate prefix.** Only `{SUBJECT}` and `{KEY_CHARACTERISTICS}` vary across banners. The rest of the prompt is character-for-character identical across the series.
3. **Gradient stays in code.** 100% consistent by construction.
4. **Multi-sample + pick-best** — set `num_images: 4` on a single call; keep the closest match to the anchor. Cost scales linearly with image count, but you only pay one quality tier across all four.

See `prompts/E-prompt-template.md` for the full reference-anchoring prompt pattern.

## Output

- **Aspect:** 16:9. **Native:** 1280×720 (or 1920×1088 cropped to 1920×1080).
- **Upscaled (Stage 2):** 2560×1440 at 2x.
- **Format:** PNG → composited PNG → web-optimized WebP/JPEG.
- **Folder:** `<project>/output/graphics/run-<YYYY-MM-DD>_<label>/` (per pipeline_init).

## Known failure modes — watch for each

1. **Checkerboard pattern** substituted for "transparent bg" → do not use that phrase.
2. **Color bleed into subject edges** in soft-edged styles → use Pattern B2b (Fal background remover) for the cleanest alpha.
3. **Over-saturation on muted tones** → add "muted, desaturated, dusty, soft" guard language. Conversely, add "vibrant" when the user wants high energy (her default — see `feedback_vibrant_default_image_color`).
4. **Style drift across the series** → reference-image anchoring via the edit endpoint + "maintain exact style" clause.
5. **Unrequested text artifacts** → "No text. No letters. No words. No watermarks."
6. **Composition drift between attempts** → use the edit endpoint with the anchor banner as `image_urls`, not fresh generations.
7. **Fal CDN URL TTL** → download immediately via the safe-image pipeline.

## Execution checklist

Before executing the batch, confirm with the user:

- [ ] Locked brand hex values for gradient stops
- [ ] Canvas dimensions (typically 1280×720 for Skool)
- [ ] Subject + key characteristics for each banner (write a dict)
- [ ] Output folder
- [ ] Naming convention (e.g. `F##_lessontype.png`)
- [ ] Visual tracker HTML location (nice-to-have; the user's preferred artifact)
- [ ] Pattern B1 (direct full-banner) or Pattern B2a/B2b (composited onto PIL gradient)?

Then: generate banner #1, stop, show the user, get explicit approval BEFORE running the rest of the batch. Banner #1 is the style anchor for the whole series — if it's wrong, the whole batch is wrong.

### Mandatory inspection workflow (Gate 1 + Gate 2) — applies to every banner

Codified 2026-05-04 evening. Both gates from the SKILL.md "Mandatory inspection workflow" section apply to course banners without exception.

**Gate 1 — per banner.** After every generate AND every upscale, build a JPG thumbnail of the deliverable, Read it, and inspect:

1. Build the thumbnail (long edge ≤ 1200 px, JPEG quality 80):

   ```bash
   sips -s format jpeg -s formatOptions 80 -Z 1200 "<run>/04_<slug>_upscaled.png" --out "<run>/_thumb_<slug>.jpg"
   ```

2. Use the `Read` tool on `<run>/_thumb_<slug>.jpg` so the agent actually sees the image.

3. Inspect:
   - **Wordmark text.** Does it read "Example Brand" exactly? If any character is mangled (this is the failure that caused the workflow to be codified), flag it loudly in the report.
   - **Eyebrow text.** If `--eyebrow "FUNDAMENTAL N"` was passed, does the rendered eyebrow read the spelled-out form ("FUNDAMENTAL TWO") or did the model still mangle it? Numerals are spelled out before the prompt is sent; render must reflect that.
   - **Headline text.** Compare to `--fundamental` arg.
   - **Tagline.** Compare to `--tagline` arg.
   - **Phoenix logo.** Top-left, color preserved, recognizable as the source phoenix file. The upscaler can blur or recolor the logo — flag if so.
   - **Composition.** Top-left clear (the prompt says so), no human figures, atmospheric only.
   - **Palette.** Matches the requested `--palette` slug.

4. The report MUST include a one-paragraph "what I see" section that quotes the actual rendered text.

**Gate 2 — after the batch.** Once all 10 (or N) banners are generated and Gate 1 inspected, dispatch an Opus Kaizen subagent to read all `_thumb_*.jpg` thumbnails and propose ONE small improvement for the next run. The proposal goes to the driver thread for the user's review BEFORE the batch is declared "done".

## Canonical Lead Boldly prompt template (v4 — atmospheric, no people, top-left clear; updated 2026-05-04 late-evening)

This is the production-quality course-banner prompt structure as updated for v4 per the user's three corrections (2026-05-04 late-evening): no human figures anywhere, brand mark composites TOP-LEFT (so the prompt must keep the top-left quadrant clear), headline group sits in the LOWER-LEFT third or lower-center. Use this as the canonical template for every fundamental in the 10-banner series. Only the curly-brace tokens vary across banners.

```
A vibrant editorial 16:9 course banner. Background is a {warm/cool} {palette-name} gradient flowing from upper-left {hex_a} to lower-right {hex_b} with soft {accent} highlights.

COMPOSITION — atmospheric and botanical only. NO human figures, NO people, NO characters, NO faces, NO silhouettes of figures. The scene is built from rising laurel branches, warm radiating light, soft watercolor botanical foliage, abstract phoenix-wing light imagery suggested in the gradient atmosphere, and depth-of-field haze. The mood is courageous, dignified, and warmly luminous WITHOUT depicting any figure.

Place the headline group — {FUNDAMENTAL_NAME_CAPS} (rendered in ALL CAPS, every letter uppercase, no title case; bold confident editorial serif), italic subtitle {tagline} below it, and small-caps eyebrow {EYEBROW_WITH_SPELLED_NUMERAL} above it — in the LOWER-LEFT THIRD of the canvas (alternative acceptable region: lower-center). Do NOT place the headline in the upper-left, upper-center, or upper-right.

Leave the TOP-LEFT QUADRANT (roughly the upper-left 25% of the canvas) relatively CLEAR of detail — that region will receive a brand mark applied in post-processing. No detail elements, no text, no focal points, no foliage crowding the top-left quadrant.

Vibrant, warm, energetic palette of {color descriptors}. Headline color cream #F5F0E8.

Style: editorial illustrated course banner in the visual idiom of high-end online learning. Warm, dignified, confident, vibrant. NOT photorealistic. NOT 3D render. NOT muted. NOT desaturated. NO people, NO human figures, NO characters anywhere in the image.
```

### Approved gradient palette pairs (5 options)

| Slug | Hex A → Hex B | Vibe |
|---|---|---|
| `terracotta` | `#C0614A` → `#8B3A26` | warm sunrise |
| `sage` | `#7D9B76` → `#4F6A4A` | grounded green |
| `wisteria` | `#8B7DA8` → `#5C4F7A` | reflective purple |
| `slate` | `#7088A0` → `#4A6078` | calm blue |
| `sage-slate` | `#7D9B76` → `#4A6078` | cool dusk (Lead Boldly alt 2026-05-04) |

### Eyebrow numeral rule — SPELL NUMBERS OUT (bug fix 2026-05-04)

gpt-image-2 mangles small editorial-style digits. "FUNDAMENTAL 10" renders as "FUNDAMENTAL 1.0", "FUNDAMENTAL 5" renders as "FUNDAMENTAL 0.5", and similar broken outputs. ALWAYS spell numbers out as words in any small-typography slot:

- ONE, TWO, THREE, FOUR, FIVE, SIX, SEVEN, EIGHT, NINE, TEN.

The eyebrow line for the Lead Boldly fundamental therefore reads `FUNDAMENTAL TWO` (not `FUNDAMENTAL 2`) and the rendered banner ships with the correct word. Apply this rule to every banner in the series. Codified 2026-05-04 after the Lead Boldly v1 numeral-mangle bug.

### Stage params (use these exactly for course-banner generation)

```json
{
  "image_size": "landscape_16_9",
  "quality": "high",
  "num_images": 1,
  "output_format": "png"
}
```

`landscape_16_9` returns 1088×608. Cost: ~$0.18 per image at `quality: "high"`. Combined with the Stage 2 strong upscale ($0.04) the validated end-to-end is **$0.22 per banner**.

## Phoenix + wordmark composite — required brand mark (codified 2026-05-04, TOP-LEFT 2026-05-04 late-evening)

Every course banner the user ships gets BOTH the phoenix logo AND the brand wordmark together, composited as a single brand mark in the **TOP-LEFT** corner of the banner (moved from bottom-right 2026-05-04 late-evening per the user's verbatim correction "Also put the logo on the top left"). The phoenix alone is incomplete — the wordmark grounds it as the named product. The wordmark sits directly under the phoenix as a stacked unit. This is per memory `feedback_brand_wordmark_on_banners.md`.

### Phoenix logo

| Spec | Value |
|---|---|
| Source | `Graphic Generator/assets/mafs_logo_phoenix.png` (288×288 RGBA) |
| Scale | 10% of banner width — ~109 px wide on a 1088-wide banner |
| Position | **TOP-LEFT** |
| Margin | 5% horizontal margin from the LEFT edge **plus** 5% vertical margin measured from the BLOCK TOP (the phoenix-plus-wordmark block as one unit, NOT the phoenix top alone — anchoring block-top keeps the wordmark on canvas in edge cases) |
| Compositing | PIL `alpha_composite` |
| Top-to-bottom order in block | phoenix → 12 px gap → wordmark line 1 → 4 px gap → wordmark line 2 |

### Wordmark "Example Brand"

| Spec | Value |
|---|---|
| Font | italic editorial serif. Use Baskerville Italic (`/System/Library/Fonts/Supplemental/Baskerville.ttc`, find italic face via `getname()`). Fall back to Times Italic if Baskerville unavailable. |
| Layout | TWO LINES — line 1: `Example`, line 2: `Brand` |
| Alignment | center-aligned to the phoenix's horizontal center |
| Size | ~16 pt for a 1088-wide banner; scale proportionally for other widths |
| Spacing | 12 px gap between phoenix bottom and line 1 baseline; 4 px between line 1 baseline and line 2 baseline |

### Wordmark color rule (luminance-aware)

Sample the average luminance of pixels in the wordmark target zone BEFORE placing the text. In v4 (top-left composite) the wordmark target zone lives in the TOP-LEFT quadrant of the banner — sample those pixels. Apply this branch:

| Background luminance | Wordmark color |
|---|---|
| `< 0.5` (dark background) | gold `#D4A437` |
| `>= 0.5` (light background) | slate-blue `#4A6078` |

Sampling reference (PIL):

```python
from PIL import Image
canvas_rgb = canvas.convert("RGB")
zone = canvas_rgb.crop((x0, y0, x1, y1))   # the rectangle the wordmark will occupy
import numpy as np
arr = np.asarray(zone, dtype=np.float32) / 255.0
# Rec. 709 luminance
lum = (0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]).mean()
wordmark_color = "#D4A437" if lum < 0.5 else "#4A6078"
```

This is per memory `feedback_brand_wordmark_on_banners.md` and replaces any prior phoenix-only composite recipe.

## Origin / Historical context — Nano Banana Pro era (deprecated 2026-05-04)

The original Style E recipe used **Nano Banana Pro** (`gemini-3-pro-image-preview` via Gemini's v1beta REST endpoint) plus a **difference-matting pipeline** (Julien De Luca, 2025-12). That pipeline is preserved here as historical record because the engineering is interesting and may be referenced for audit of any banner produced before 2026-05-04.

The Gemini-era pipeline ran two passes per banner:

1. **White pass.** Generate the illustration on `EXACTLY hex color #FFFFFF (RGB 255, 255, 255)` with the `EXACTLY` qualifier (Philschmid pattern), a 2-pixel white margin, and a forbidden-pure-white-in-subject clause.
2. **Black pass.** Pass the white-pass image back to Gemini as input via the **edit** call (not a fresh generation, which would drift composition). Prompt: *"Change the white background to a solid pure black. Use EXACTLY hex color #000000 (RGB 0, 0, 0). Keep every other pixel of the illustration exactly unchanged — subject position, colors, linework, shading, all identical."*
3. **Alpha recovery (math).** For each pixel, alpha is the fraction of "distance to opacity" based on how far the white-pass and black-pass versions diverge:
   ```python
   def recover_alpha(img_white, img_black):
       W = np.asarray(img_white, dtype=np.float32)
       B = np.asarray(img_black, dtype=np.float32)
       pix_dist = np.linalg.norm(W - B, axis=2)
       bg_dist  = np.sqrt(3 * 255**2)              # 441.67
       alpha    = np.clip(1 - pix_dist / bg_dist, 0, 1)
       a_safe   = np.where(alpha > 1e-3, alpha, 1)
       rgb      = (B / a_safe[..., None]).clip(0, 255)
       rgba     = np.dstack([rgb, alpha * 255]).astype(np.uint8)
       return Image.fromarray(rgba, mode="RGBA")
   ```
   Un-premultiplying from the **black** pass specifically: black × 0 = 0, the cleanest color recovery. White-pass un-premultiply injects white.
4. **Composite onto the PIL gradient.** Same Step D as the current recipe.

**Why this pipeline is deprecated:** the directive was codified that gpt-image-2 (Fal) is the engine for all new image generation, with no Gemini direct API anywhere. The white-pass/black-pass difference-matting trick was a workaround for Gemini's lack of true alpha support. gpt-image-2 has the same constraint via Fal (transparency not supported), but Fal exposes a clean background-removal chain (`fal-ai/imageutils/rembg`, `fal-ai/birefnet`) which produces a true RGBA PNG with one extra call. That chain replaces the two-pass difference-matting recipe entirely.

The Gemini-era assets — research log, citations, and the original 33-banner production batch produced via this pipeline — live at `<project-dir>/research/2026-04-16_nano-banana-pro_course-banner-pipeline-research.md` and `<project-dir>/scripts/`. Do not regenerate the production batch.

## Source

Consolidated from `~/.claude/skills/nano-banana-course-banners/SKILL.md`. Engine corrected to gpt-image-2 (Fal). The difference-matting pipeline was moved to the historical-context section.

Created 2026-04-30. Engine corrected 2026-05-04.
