# Multi-Tenant Brand Research for /graphics

**Date:** 2026-04-30
**Audience for the system:** the user's clients (GenX women, mid-career business owners) and team. Not designers.

---

## Top 5 load-bearing decisions

1. **Upload-and-extract default, not type-your-hex.** Canva, Adobe Express, Recraft default to extraction. Our audience has logos and vibes, not brand kits. (§1, §8)
2. **ColorThief for image color extraction.** Purpose-built for logos, Pillow-only, MIT, median-cut beats k-means on antialiased edges. (§2)
3. **BeautifulSoup + cssutils for HTML font extraction. HTML is parsed, never rendered. Every extracted string passes through `bleach.clean(text, tags=[], strip=True)`.** (§3, §7)
4. **MVP: re-render the 8 examples with gpt-image-1, brand colors named verbatim.** Pipeline already runs on gpt-image-1 via Fal. Recraft V3 = clean phase-2 swap for true hex-locked color. (§6)
5. **Keep `brand.json` flat for the renderer hot path; add a DTCG export adapter.** Future-portable to Style Dictionary, Tokens Studio, Figma variables. (§5)

---

## 1. Prior art — bring-your-own-brand surveys

- **Canva Brand Kit (Pro).** Inputs: logos, palettes, fonts, voice notes. Brand Kit Builder pulls logos/colors/public fonts from a URL or PDF using AI. **Steal:** auto-extract first, manual override. ([Canva](https://www.canva.com/help/brand-kit-builder/))
- **Adobe Express.** One button: "Extract brand from upload" pulls colors, fonts, logos in one step. **Steal:** one verb, one upload. ([Adobe Express](https://www.adobe.com/express/create/brand-kit))
- **Recraft V4.** Hex palettes, typography; no auto-extract. `colors` parameter is a hard constraint at generation. **Steal:** colors actually lock. ([Recraft V4](https://www.mindstudio.ai/blog/what-is-recraft-v4-ai-image-model-brand-assets))
- **Ideogram.** Up to three style reference images become reusable Style Codes. **Steal:** input ceiling IS the UX. ([Ideogram 3](https://ucstrategies.com/news/ideogram-3-prompt-adherence-pricing-api-guide-2026/))
- **Figma / Tokens Studio.** Designers create by hand; plugin exports W3C DTCG JSON. **Steal:** the export format. ([Tokens Studio](https://docs.tokens.studio/manage-settings/token-format))

**Best fits: Canva's Brand Kit Builder + Adobe Express's "Extract brand."** Both pre-fill so the user is editing, not authoring. the user's clients know what their logo looks like, not hex codes.

**Implication:** Default landing state is one drop zone labeled "Upload your logo." Hex/font fields pre-fill from extraction and are editable, never blank-required.

---

## 2. Color extraction from uploaded images

| Library | Algorithm | Logos | Photos | Footprint | License |
|---|---|---|---|---|---|
| **ColorThief** | Median-cut | Strong | Decent | Pillow only | MIT |
| **Pillow `quantize()`** | Median-cut/octree | Good (post-curate) | Good | None | HPND |
| **scikit-learn k-means** | k-means | OK; antialiased halos cluster badly | Best | Heavy | BSD-3 |
| **haishoku** | Median-cut on Pillow | Fine | Fine | Pillow only | MIT |
| **extcolors** | Pixel-bucket + CIE76 | Strong, returns frequency | Strong | Small | MIT |

Sources: [ColorThief](https://github.com/fengsp/color-thief-py), [Quantize benchmark](https://github.com/Chadys/QuantizeImageMethods), [sklearn k-means](http://scikit-learn.org/stable/auto_examples/cluster/plot_color_quantization.html), [extcolors](https://github.com/CairX/extract-colors-py).

**Why median-cut wins on logos.** Antialiased edges on flat fills outvote brand colors in naive histograms. Median-cut partitions by color-cube extent; k-means clusters by pixel count and returns two near-identical teals from the antialiased halo.

**Recommendation: ColorThief.** Battle-tested on logos, single dep, MIT. Wrap with: strip near-white/black background pixels, dedupe within ΔE < 5 in Lab space, present top 8 mapped to card_a..card_h.

**Implication:** `lib/extract_colors.py` uses ColorThief, returns 8 hex codes that pre-fill the swatches.

---

## 3. Font detection from HTML / CSS

**Parsing: BeautifulSoup + cssutils.** Regex is brittle on real CSS; headless browser is overkill. cssutils handles `@import`, `@font-face`, font-family parsing; disable network with `lambda url: None` fetcher. ([cssutils](https://pythonhosted.org/cssutils/docs/parse.html))

**Signals in priority order:**
1. `<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=...">` — gold standard.
2. `@import url('https://fonts.googleapis.com/...')` — same.
3. `@font-face { font-family: ... }` — capture name only.
4. `font-family` on `body`, `h1`, `h2`, `p` — first non-generic wins.
5. Inline `style="font-family: ..."`.

**Edge cases:** System stacks (`-apple-system, ...`) → map to Inter. Generic fallbacks (`serif`, `sans-serif`) → ignore. Web-safe (Georgia, Helvetica) → keep name, flag for substitute approval.

**Security:** `.html` is **never rendered**, only parsed. Otherwise: XSS via `<script>`, exfil via `<img src="https://attacker/?...">`, iframes. Mitigation: parse-only, then `bleach.clean` on every extracted string. Full checklist in §7.

**Recommended pipeline:** Read upload (reject >2MB). BeautifulSoup with `lxml`. Walk `<link>`/`<style>` and pass to cssutils with network-disabled fetcher. Extract Google Fonts URLs (parse `family=`), `@font-face` names, and computed `font-family`. Rank: heading = first non-generic from `h1`/`h2` or first Google Font; body = `body` or second Google Font; mono = any monospace, else `JetBrains Mono`. Run every string through `bleach.clean(s, tags=[], strip=True)`. **Reconstruct** `google_fonts_url` from validated names — never copy the user's: `https://fonts.googleapis.com/css2?family=<heading>&family=<body>&display=swap`. Return `{heading, body, mono, google_fonts_url}`.

**Implication:** `lib/extract_fonts.py` returns the four-key typography object the schema expects. URL is always reconstructed.

---

## 4. Brand voice from text descriptions

**Direct Haiku 4.5 call.** Prose like "calm, mineral-forward skincare brand" → JSON: `palette_suggestion` (3-5 hex), `aesthetic_keywords` (5-8), `anti_style`. Haiku 4.5 handles structured JSON reliably; ~one cent per extraction. ([Claude structured output](https://baz.co/resources/how-to-achieve-structured-output-in-claude-3-7-three-practical-approaches))

Recraft and Midjourney style refs accept image references, not text-to-style. Canva uses voice notes as text guidance, not structured params. Nobody in consumer tooling converts prose to JSON design tokens.

**Yes, lightly. Routing: Haiku 4.5, not Opus.** Tight schema, short prose, one-twentieth the cost. Suggestions pre-fill (palette, anti_style, aesthetic keywords appended to each card's prompt) — never authoritative.

**Implication:** `lib/extract_voice.py` is a single Haiku 4.5 call returning `{palette_suggestion, anti_style, aesthetic_keywords}`.

---

## 5. Industry-standard brand kit / design token schemas

**W3C Design Tokens Format Module 2025.10** is the first stable spec (Oct 2025). Tokens Studio, Style Dictionary, and Figma variables all support or are migrating. ([Spec stable](https://www.w3.org/community/design-tokens/2025/10/28/design-tokens-specification-reaches-first-stable-version/), [DTCG format](https://www.designtokens.org/tr/drafts/format/), [Tokens Studio](https://docs.tokens.studio/manage-settings/token-format))

Files `.tokens` or `.tokens.json`. `$value`, `$type`, `$description` properties. Composite types for typography/shadow/gradient. Aliases via `{group.token}`.

**Should `brand.json` align? Hybrid.** The renderer needs flat 8-card structure for fast template substitution. DTCG nested-leaf shape is awkward for the hot path but right for export. Keep existing schema as internal source of truth; add a DTCG export adapter.

**10-line example schema (DTCG export shape):**
```json
{
  "$schema": "https://designtokens.org/schemas/tokens-format-1.0.json",
  "color": {
    "background": { "$value": "#f5efe6", "$type": "color", "$description": "cream parchment" },
    "card_a":     { "$value": "#d18358", "$type": "color", "$description": "terracotta — soft watercolor" }
  },
  "typography": {
    "heading": { "$value": { "fontFamily": "Inter", "fontWeight": 600, "fontSize": "32px" }, "$type": "typography" },
    "body":    { "$value": { "fontFamily": "Inter", "fontWeight": 400, "fontSize": "16px" }, "$type": "typography" }
  }
}
```

**Implication:** Keep `brands/<slug>.json` flat. Add `lib/export_dtcg.py` for on-demand `.tokens.json` conversion.

---

## 6. AI image generation with brand consistency

| Engine | Color control | Style anchor | $ / 1024² | Notes |
|---|---|---|---|---|
| **gpt-image-1 (Fal)** | Prompt-mention only | Up to 16 ref images | ~$0.04-0.17 | What our pipeline already runs. |
| **Recraft V3 / V4** | True hex-locked `colors` param | Style ref image | ~$0.04-0.06 | Brand-consistency gold standard. |
| **Ideogram V3** | Custom palette | 3 style refs, Style Codes | $0.04-0.075 | Strong text-in-image. |
| **Midjourney v8 + --sref** | Prompt + sref code | --sref system | ~$0.003-0.01 | No official API. |
| **Flux 2 Pro + LoRA** | Trainable per brand | Reference image | ~$0.02-0.05 + training | Heaviest setup. |
| **NotebookLM infographic** | None | None | n/a | Closed product, no brand customization. |

Sources: [gpt-image-1](https://developers.openai.com/cookbook/examples/multimodal/image-gen-models-prompting-guide), [Recraft colors](https://www.recraft.ai/blog/how-to-generate-ai-images-in-specific-colors), [Ideogram pricing](https://ideogram.ai/features/api-pricing), [Atlas 2026](https://www.atlascloud.ai/blog/guides/best-ai-image-generation-models-2026), [Flux LoRA](https://www.mindstudio.ai/blog/what-is-flux-2-dev-lora).

**MVP: re-render with gpt-image-1, brand colors named verbatim.** The pipeline already runs on it; the prompts already use plain-English color slots (`background_label`, `card_a_label`) that substitute cleanly. Switching engines means rewriting eight prompts, the Fal wrapper, and the verifier.

**Phase-2 candidate: Recraft V3 via Fal** behind a `--engine recraft` flag — same provider, swappable, true hex-locked output. When a client says "EXACTLY this teal," Recraft delivers; gpt-image-1 does not.

**Implication:** Brand-aware prompts work tonight via slot substitution. Recraft swap is a follow-up, not a blocker.

---

## 7. Security — HTML and image uploads

**Threat model:** A user uploads HTML or PNG that, when processed, embeds active content into the brand profile, then renders into a Watchtower brief the user opens. Concerns: code execution in their session, silent exfiltration.

**HTML risks:** `<script>` execution; `<img>`/`<iframe>` external URLs leak IP and referrer; CSS `url()` references leak; HTML smuggling via mismatched MIME.

**Image risks:** Polyglots bypass MIME checks. Malformed PNG/JPEG triggers Pillow bugs. **SVG is the worst** — XML carries inline `<script>` and `xlink:href` exfil. Reject SVG. EXIF carries attacker-controlled strings. Decompression bombs DoS the worker.

Sources: [Polyglot attacks](https://arxiv.org/html/2407.01529v1), [SVG security](https://www.svggenie.com/blog/svg-security-best-practices), [Image upload threats](https://dev.to/ra_vi_51d9667e07aa0984631/the-hidden-threat-in-every-image-why-your-upload-validation-is-broken-36d1), [bleach](https://pypi.org/project/bleach/), [OWASP XSS](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html).

**Must-have sanitization checklist:**
- [ ] Reject any upload above 2MB.
- [ ] Reject SVG entirely. PNG, JPG, WebP only for images. HTML only for HTML.
- [ ] `Image.MAX_IMAGE_PIXELS = 50_000_000` before any decode.
- [ ] Validate with Pillow `verify()` then `open()`; reject on failure.
- [ ] **Re-encode every image** — decode to raw pixels, save back as fresh PNG. Content Disarm & Reconstruction kills polyglots and EXIF in one step.
- [ ] Strip all EXIF/metadata on re-encode.
- [ ] HTML files: parse only, never render. Original bytes go to a non-served path or are discarded.
- [ ] `bleach.clean(text, tags=[], strip=True)` on every extracted string before persisting.
- [ ] Validate hex colors against `^#[0-9a-fA-F]{6}$`. Reject anything else.
- [ ] Validate Google Font names against `^[A-Za-z][A-Za-z0-9 ]{0,40}$`. Reconstruct `google_fonts_url`.
- [ ] CSP on intake brief and picker: `default-src 'self'; img-src 'self' data: https://fonts.gstatic.com; style-src 'self' https://fonts.googleapis.com 'unsafe-inline'`. No inline scripts; no external image hosts.

**Implication:** `lib/sanitize_uploads.py` is its own module. Nothing reaches `brands/<slug>.json` without passing through it.

---

## 8. UX for non-designers

**Hex as primary path? No.** Hex is a fallback that pre-fills from extraction. Primary verb is "upload" or "drop your logo."

**"Pick from my logo" as default? IS the default.** Big drop zone first; underneath in smaller type: prose paste, URL paste, manual entry. Hierarchy enforces the path.

**Field count.** For the user's audience, 3-5 visible is comfort zone; >7 risks abandonment. ([UXmatters](https://www.uxmatters.com/mt/archives/2011/09/wizards-versus-forms.php))

**Wizard or single page? Hybrid — single page, three scrolled sections.** Wizards win for new users, but add back-button clicks per field correction. Our intake is short enough that scrolled sections win. ([Optimal Workshop](https://blog.optimalworkshop.com/to-wizard-or-not-to-wizard-designing-forms-that-work/), [Patternfly](https://medium.com/patternfly/comparing-web-forms-a-progressive-form-vs-a-wizard-110eefc584e7)) Sections: (1) basics — name, tagline, logo. (2) colors — 8 swatches. (3) typography — heading/body/mono Google Font dropdowns.

**Recommended intake flow:**
1. Single page, three scrolled sections.
2. Default landing: drop zone "Drop your logo here." Underneath: URL paste, prose paste, manual entry.
3. On upload: ColorThief → 8 pre-filled swatches; brand name from filename.
4. On URL paste: server-side fetch; extract colors and fonts.
5. On prose paste: Haiku 4.5 → palette suggestion, anti_style, keywords.
6. Every field editable; nothing required if extraction succeeded.
7. One CTA: "Generate my picker." No save-and-continue v1.
8. **Live preview pane** (right desktop, below mobile) updates as swatches change — most-cited "steal" pattern.
9. Progressive disclosure: per-card labels, anti_style override, mono under "Advanced."
10. No login, no save, no account v1. One shot.

**Implication:** `brand-intake/intake-brief.html` becomes the form above. `lib/extract_colors.py`, `lib/extract_fonts.py`, `lib/extract_voice.py`, `lib/sanitize_uploads.py` are the four backing modules. CTA writes `brands/<slug>.json` and triggers `render-picker.py`.
