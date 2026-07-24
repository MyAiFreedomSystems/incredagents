# Engine Comparison for Multi-Tenant Brand Pipeline
**Date:** 2026-04-30
**Decision:** Stay with gpt-image-2 or swap engines for the brand pipeline (each user uploads brand → 8 example images regenerated in their colors and typography).

---

## 1. gpt-image-2 via Fal (current default)

**One-liner:** OpenAI's latest text-to-image model, served on Fal. Strong prompt adherence, best-in-class typography rendering.

**Brand-consistency features:** None natively. The Fal endpoint accepts `prompt`, `image_size`, `quality`, `num_images`, `output_format`, `sync_mode`. No image-reference input on the standard endpoint, no color palette parameter, no style anchors. The editing endpoint adds `mask_image_url` for inpainting (a workaround, not a brand-kit feature). Locking a multi-tenant brand means engineering the prompt and accepting drift.

**Per-image cost on Fal:**
- 1024×1024: $0.01–$0.22 (low to high quality)
- 1024×768: $0.01–$0.15
- 1920×1080: $0.01–$0.16

**Link:** https://fal.ai/models/fal-ai/gpt-image-2

---

## 2. Recraft (recraft.ai)

**What it is:** AI image-generation platform built for designers and brand teams. Currently on Recraft V4 (released February 2026). Generates raster AND vector graphics.

**Brand kit support — the headline:** Upload images that represent the brand and Recraft creates a "reusable, editable style" without model training. You can pass exact hex color codes in the API request and the model generates using those colors. It maintains a catalog of named style anchors (digital illustration, grain photography, retro cartoon, technical drawing, others) that apply consistently across generations. This is the multi-tenant brand-lock primitive the pipeline needs.

**Pricing:**
- **Free tier:** 50 daily credits, personal use only, images public, no commercial license.
- **Pro:** $25/month (some sources cite $10/month for 1,000 credits as entry tier).
- **Team:** $30/user/month.
- **API:** Included on Pro and Team. Per-operation costs published (Vectorization $0.01, Remove BG $0.01, Crisp Upscale $0.004). Per-image generation cost on the API not surfaced cleanly in public pages; the Recraft API pricing page has the authoritative table.

**Self-hosted / Ollama:** No. Recraft is a closed cloud service. No Ollama equivalent, no on-prem version. It is a product you call via API, not a model you pull.

**Why a brand-pipeline build cares vs. gpt-image-2:** Recraft was designed for this exact job — multi-tenant style + color + reference-image lock through one API call. Replicating that on gpt-image-2 means hand-engineering prompts and accepting per-tenant drift.

**Link:** https://www.recraft.ai/docs/api-reference/getting-started

---

## 3. Higgsfield (higgsfield.ai)

**What it is:** AI content platform offering BOTH image and video generation. Hosts third-party models including gpt-image-2, Kling 3.0, Sora 2, Veo 3.1, Soul 2.0, Seedance 2.0. Positions as "infrastructure for AI Video & Image Gen."

**Brand-consistency features:** "Soul ID Character" for character consistency, "Character Swap," and "Soul Moodboard" for style-reference uploads. Real features, oriented toward character consistency for video, not multi-tenant brand-kit generation at scale.

**Pricing:** Starter $15/month, Plus $39/month, Ultra $99/month (billed annually). Credit-based — videos 20–50 credits, images 0.25–5 credits. Credit packs (100 for $5).

**API access:** Higgsfield offers an MCP endpoint ("Higgsfield MCP — end-to-end content creation inside any AI agent"). A clean public REST API for programmatic per-user generation is not surfaced on the main site. The MCP path may not fit a multi-tenant SaaS pipeline cleanly.

**Why it might or might not fit:** Higgsfield is the right tool when video is the primary output. For a still-image brand pipeline (the actual use case tonight), it is more product than the job needs and the API story is weaker than Recraft's.

**Link:** https://higgsfield.ai/

---

## For tonight's brand pipeline MVP — recommendation

**Recraft.** It is the only one of the three with a published, documented brand-kit primitive (hex colors in the API request, uploaded reference images locking palette and style, named style anchors) — the exact shape of the multi-tenant pipeline. https://www.recraft.ai/docs/api-reference/getting-started

---

## If the user wants to research further

- Recraft API getting-started: https://www.recraft.ai/docs/api-reference/getting-started
- Recraft pricing: https://www.recraft.ai/pricing
- Fal gpt-image-2 model card: https://fal.ai/models/fal-ai/gpt-image-2
