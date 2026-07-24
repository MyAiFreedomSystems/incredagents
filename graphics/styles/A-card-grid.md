# Style A — CARD GRID

## When to use

Editorial card grid via **NotebookLM web app** (`nlm` CLI). Five cards arranged 3+2, color-blocked rounded containers with text-beside-icon layout, decorative top accents, four-color locked palette, warm cream background. The validated 99-module the course site look. Use this when:

- Producing 10+ illustrated cards in a matching editorial style.
- Source content is text (markdown, transcripts, notes) with a clear teaching structure (title + outcome + several teaching beats).
- You need legible in-image text (labels + captions) that survives downscaling for thumbnails.
- You want the NotebookLM visual language: color-blocked rounded containers, text beside icon, decorative top accents, four-color palette, warm cream background.

Do NOT use for: single one-off images (use Style H or G), photoreal/stylized art (use Flux or Imagen), images where text must NOT be legible, brands with more than ~4 palette colors.

## Engine

**Engine:** NotebookLM (web app) via the `nlm` CLI. NotebookLM auto-generates the editorial card-grid infographic from a notebook source set; the agent uploads the polished module JSON as a notebook source and triggers the infographic feature.

**Authentication:** `nlm` CLI auth is per-machine. No env var needed. If `nlm` returns "Authentication expired" or redirects to accounts.google.com, run the recovery skill — `bash ~/.claude/skills/notebooklm-auth-recovery/recover.sh` — per workspace Hard Rule 12. **Do NOT tell the user to "run nlm login interactively."** Run the recovery recipe.

**Why NotebookLM and not gpt-image-2:** Style A is the *actual classic NotebookLM auto-generated infographic*. The whole point is the look NotebookLM ships natively — the four-color editorial palette, the warm parchment, the color-blocked rounded cards. gpt-image-2 cannot reproduce that look directly because the look is a NotebookLM template, not a generated illustration. For single hero illustrations in the same editorial *language*, use Style B (gpt-image-2) instead.

## Pipeline

Three preparation scripts, then the NotebookLM trigger.

1. `build-modules.mjs` — parses every `.md` under the content root into `modules/module_<id>.json`. Extracts title, outcome, fundamental, splits the body by `---` into teaching beats. One-time setup per content change.
2. `polish-cards.mjs` — sends each module's full body to a polish-tier LLM (Sonnet or equivalent) with a system prompt that produces a one-line `teaching_subtitle` and 4–5 cards as `{label, caption, icon_hint}`. Labels are 2–5 word ALL-CAPS action phrases. Captions are 12–22 word teaching sentences (prefers verbatim killer lines). Bans AI-speak: "flinching", "delve", "unpack", "journey", "embark", "landscape" (figurative), "paradigm", "holistic", "synergy", "leverage" (as a verb). Accepts custom forbidden-word mappings per project.
3. **Upload to NotebookLM** — push the polished module JSON as a source into a NotebookLM notebook via the `nlm` CLI. NotebookLM ingests the source.
4. **Trigger the infographic feature** — invoke NotebookLM's editorial infographic generator on that source set. NotebookLM produces the 2752×1536 card-grid PNG natively.
5. **Download the result** — save through the safe-image pipeline (integrity-checked).

NotebookLM produces the final asset at native 2752×1536. **No upscale stage required for Style A** — Stage 2 of the global pipeline is for gpt-image-2's 1024×1024 output, not for NotebookLM. Stage 3 (web-optimize) still applies for any web/social delivery.

**Cost (NotebookLM):** included in the user's Google subscription — no per-image token cost. Polish step ≈ $0.0004/module. Effectively free per image after subscription.

## Prompt template

See `prompts/A-prompt-template.md` for the full module-JSON schema NotebookLM ingests. The structure NotebookLM renders into is:

- **STYLE block:** crisp flat editorial illustration, NOT watercolor / painterly / 3D.
- **PALETTE block:** four hex values repeated inside every card slot.
- **MOOD block:** warm, friendly, welcoming, inviting.
- **LAYOUT block:** title banner top, pill tag, teaching subtitle, 3–5 color-blocked rounded container cards, varied grid sizes, icon LEFT with divider-dot separator, label + caption RIGHT, decorative top accents (dots / waves / half-moon), footer with palette dots.
- **CONTENT block:** module-specific title, subtitle, cards.
- **TEXT RULES block:** render verbatim, English only, no extra text, no Chinese / Japanese / watermarks / logos.

**Locked palette (legacy 4-color):** `#C0614A` rust, `#7D9B76` sage, `#8B7DA8` mauve, `#7088A0` steel. Background: `#F5EBD9` warm parchment.

**Anti-style:** watercolor, gouache, ink wash, painterly, brushy, 3D, CGI, photorealism, neon, fluorescent, oversaturation, Chinese characters, watermarks, logos, URLs.

**DO:** clean flat illustrated icons, rounded lozenge containers, soft drop shadows, text-beside-icon layout, thin vertical divider line with a small dot between icon and text, geometric dot patterns in one top corner, loose arc or half-moon in another corner, a few wave lines in a third corner, thin parchment footer line with four palette dots centered.

## Module JSON schema (input to NotebookLM)

```json
{
  "id": "01_1_1",
  "title": "Understand — What Principles Actually Are",
  "subtitle": "Principles and Priorities",
  "teaching_subtitle": "Your business decisions are always driven by a hidden chain of principles, values, and priorities.",
  "cards": [
    {
      "label": "THE HIDDEN CHAIN",
      "caption": "Principles inform values, values inform priorities, priorities inform what gets done.",
      "icon_hint": "nested chain links fading out, with each link labeled progressively"
    }
  ],
  "source_file": "01_Principles_and_Priorities/1.1.1_understand_what_principles_actually_are.md"
}
```

## Output

- **Native:** 2752×1536 directly from NotebookLM. No upscale stage required.
- **Format:** PNG.
- **Folder:** `<project>/output/graphics/run-<YYYY-MM-DD>_<label>/` (per pipeline_init).

## Standard operating procedure

1. Drop source `.md` files into the content root with YAML frontmatter (`title`, `outcome`, `fundamental`) and `---` separators in the body.
2. Run `build-modules.mjs` once.
3. Run `polish-cards.mjs` — inspect a sample JSON and confirm labels read in the teacher's voice. Iterate on the system prompt's forbidden-word list + example block if not.
4. Upload ONE polished module to NotebookLM and trigger the infographic feature. Review in context.
5. If style is right, run the full batch through NotebookLM. If not, iterate on the polish prompt (keep prior runs in their own folders for comparison).
6. Run Stage 3 (web-optimize) on each NotebookLM output for any web/social delivery.
7. Build a gallery so the user can compare iterations side-by-side.

## Critical failure modes

1. NotebookLM auth expired → run `bash ~/.claude/skills/notebooklm-auth-recovery/recover.sh` per workspace Hard Rule 12 — do not defer.
2. Regex-extracted labels read like word salad → always polish via LLM before NotebookLM ingest.
3. Watercolor/painterly/gouache default for "editorial illustration" → explicit anti-style clauses required in the polish prompt.
4. Palette drift — rust dominates → repeat the hex list inside every card slot.
5. Redundant captions that restate the label → caption must ADD, not ECHO. Enforce with examples.
6. Forbidden AI-speak → polish prompt must explicitly ban ghostwriter artifacts.
7. Overwriting iterations destroys comparison history → every run writes to its own `runs/<label>/` folder.

## Origin / Historical context

The validated batch was generated with **Nano Banana Pro** (`gemini-3-pro-image-preview` via Gemini's v1beta REST endpoint). That batch is preserved in production at `<project-dir>/images/ClaudeCode/_final/` and is **not to be regenerated**.

**Engine direction changed.** the directive was codified that gpt-image-2 (Fal) is the new default and that NotebookLM web app — not Nano Banana, not the Gemini direct API — is the engine for Style A going forward. The Gemini-era pipeline (`generate-nano.mjs` + `gemini-3-pro-image-preview` REST + Fal clarity-upscaler 2x) lives on in the production scripts at `<project-dir>/scripts/` for audit and re-use of the 99-module artifacts only.

## Source

Consolidated from `~/.claude/skills/notebooklm-style-infographics/SKILL.md`. Engine corrected to NotebookLM web app . Full iteration log and research sources for the original Nano Banana Pro batch in `<project-dir>/scripts/module-images/README.md`.

Engine corrected.
