# Reference Image Library — Index

This is the searchable log of every reference image the user has approved for use as a style/composition exemplar in image generation. **Always grep this file first** before asking the user about reference images — if a stored reference fits, name it and offer to use it before they has to recall what's available.

---

## Naming convention

Files in this folder follow:

```
<intent>_<style>_<vibe>.<ext>
```

Examples:
- `logo_excalidraw-handdrawn_vibrant.png` — a logo reference, hand-drawn Excalidraw style, vibrant
- `slide_whiteboard-pencil_high-energy.png` — a slide reference, whiteboard pencil look, high energy
- `infographic_notebooklm-editorial_warm-cream.png` — infographic, NotebookLM editorial, warm cream palette
- `palette_vibrant-5color.png` — a 5-color palette swatch, vibrant
- `logo_emblem-badge_navy-gold.png` — a badge/emblem logo, navy + gold

Use kebab-case inside each segment. Lowercase only. No spaces. Stick to the segment order so grep + visual scan stay predictable.

---

## How to add a reference

1. Drop the image into `~/.claude/skills/image-pipeline/references/` using the naming convention above.
2. Append a row to the table below with: filename, intent, style tag, vibe tag, "use when", the user's notes.
3. Verify the file is intact with `verify_image` from `lib/safe-image.sh` (catches truncated drops).

---

## Index

| Filename | Intent | Style | Vibe | Use when | the user's notes |
|---|---|---|---|---|---|
| _(empty — drop your first reference here)_ | | | | | |

---

## Standing palette + vibe rules

- **Default vibrancy: HIGH.** the user explicitly flagged the early `whiteboard-explainer-slide` runs as muted / low-energy and said "energy is low — I don't want that." When the brief doesn't specify, lean vibrant + saturated. Reach for soft-pastel only if the user names it.
- **Cream-paper backgrounds** (`#F4EDE0` / `#F5EBD9`) are an established editorial-infographic device but **not** their default for everything — they read as low-energy unless the foreground colors are vibrant.
- **Editorial 4-color** (rust `#C0614A`, sage `#7D9B76`, mauve `#8B7DA8`, steel `#7088A0`) is the locked NotebookLM-style palette, used for the 100-image Skool series. Use only when the brief is specifically for that style.
