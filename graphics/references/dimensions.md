# Platform Dimensions Reference

Canonical pixel dimensions per platform/use-case. The /graphics skill checks here BEFORE asking the user for dimensions. If a platform is here, propose its standard. If it's not here, research the platform's current canonical dimension, propose a default, and confirm with the user before generating.

**Last verified 2026-04-30. Re-verify any platform not touched in 6+ months.**

| Use case | Pixel dimensions | Aspect | Notes |
|---|---|---|---|
| **Skool — Module banner (web-optimized)** | 1000 × 558 | 16:9 | Final ship size for module banners after the upscale + web-optimize pipeline. Matches preset 1 of `lib/ask-dimensions.sh`. Codified 2026-05-04. |
| **Skool — Course banner** | 1280 × 720 | 16:9 | Top of course page. Logo and brand colors front-and-center. |
| **Skool — Module thumbnail** | 1280 × 720 | 16:9 | Lesson card. Title text + key visual. |
| **Skool — Community cover** | 1280 × 720 | 16:9 | Community top banner. |
| **Skool — Profile cover** | 1280 × 360 | ~3.55:1 | User profile banner. |
| **YouTube — Channel banner** | 2560 × 1440 (safe area 1546 × 423) | 16:9 | Renders cropped on mobile/TV; design within safe area. |
| **YouTube — Video thumbnail** | 1280 × 720 | 16:9 | Title text large, high-contrast. |
| **YouTube — End screen** | 1280 × 720 | 16:9 | Last frame of video. |
| **Instagram — Square post** | 1080 × 1080 | 1:1 | Feed default. |
| **Instagram — Portrait post** | 1080 × 1350 | 4:5 | Better feed real estate. |
| **Instagram — Story / Reel** | 1080 × 1920 | 9:16 | Vertical full-screen. |
| **Watchtower — Brief image** | 1080 × 1080 | 1:1 | Card display in the user's brief reader. |
| **Facebook — Post image** | 1200 × 630 | ~1.9:1 | Link preview share size. |
| **Facebook — Cover photo** | 1640 × 924 | 16:9 | Page header. |
| **LinkedIn — Post image** | 1200 × 627 | ~1.9:1 | Feed post. |
| **LinkedIn — Article cover** | 1280 × 720 | 16:9 | Long-form post header. |
| **LinkedIn — Company banner** | 1128 × 191 | ~5.9:1 | Page header. |
| **X (Twitter) — Post image** | 1600 × 900 | 16:9 | Inline feed image. |
| **X (Twitter) — Header banner** | 1500 × 500 | 3:1 | Profile top. |
| **Generic landing-page hero** | 1920 × 1080 | 16:9 | Above-the-fold web hero. |
| **Whiteboard explainer slide** | 1920 × 1080 | 16:9 | Conference / training deck slide. |
| **Pitch deck slide** | 1920 × 1080 | 16:9 | Standard 16:9 deck. |
| **Square pitch slide (Gamma)** | 1080 × 1080 | 1:1 | Gamma square layout. |

## Standard for /graphics example brief

When generating canonical examples for the /graphics example-brief.html picker, use **1024 × 1024** (1:1 square). All 8 example PNGs share that dimension so the user can compare aesthetic at a glance without aspect-ratio noise. This is the picker dimension only — actual production generations use the dimension from the use case above.

## When the platform isn't listed

1. Read this file first.
2. If the platform isn't here, research the platform's current canonical specs (the platform's help/creator docs is the source of truth — recommendations from blogs are dated within months).
3. Propose the dimension to the user with the source URL.
4. After their confirmation, append the new platform to this table with the date verified.

## gpt-image-2 dimension presets via Fal

The Fal `gpt-image-2` endpoint accepts a `image_size` parameter. Common values:

| Fal preset | Pixel output |
|---|---|
| `square_hd` | 1024 × 1024 |
| `square` | 512 × 512 |
| `portrait_4_3` | 768 × 1024 |
| `portrait_16_9` | 608 × 1088 |
| `landscape_4_3` | 1024 × 768 |
| `landscape_16_9` | 1088 × 608 |

For arbitrary dimensions (e.g., 1280×720 Skool banner), Fal accepts `{"width": 1280, "height": 720}` instead of a preset.

## /graphics ASK-FIRST script presets

The /graphics skill MUST ask the user for output dimensions before any image-generation API call. The canonical interface is `~/.claude/skills/graphics/lib/ask-dimensions.sh`. Run interactively, or non-interactively with `--non-interactive --preset N`.

| Preset | Label | Width × Height | Max long edge |
|---|---|---|---|
| 1 | Skool module banner (16:9, web-optimized) | 1000 × 558 | 1000 |
| 2 | Open Graph / social preview (1.91:1) | 1200 × 628 | 1200 |
| 3 | YouTube thumbnail (16:9) | 1280 × 720 | 1280 |
| 4 | YouTube channel banner (16:9 wide) | 2560 × 1440 | 2560 |
| 5 | Instagram post (square) | 1080 × 1080 | 1080 |
| 6 | Instagram story / Reels (9:16 vertical) | 1080 × 1920 | 1920 |
| 7 | LinkedIn post image (1.91:1) | 1200 × 627 | 1200 |
| 8 | Print / hi-res deck (no max edge) | 4096 × 4096 | 4096 |
| 9 | Custom — the user types the exact dimensions | (interactive only) | (max(W, H)) |

The script writes three lines to stdout for the calling agent to parse:

```
WIDTH=<int>
HEIGHT=<int>
MAX_LONG_EDGE=<int>
```

`MAX_LONG_EDGE` is the value to pass to the optimize step's `--width` arg. For vertical formats (preset 6) `MAX_LONG_EDGE` equals `HEIGHT`; for landscape and square it equals `WIDTH`.

If the table above and the script's preset arrays drift apart, the script is the source of truth — update this table to match.

Created 2026-04-30.
