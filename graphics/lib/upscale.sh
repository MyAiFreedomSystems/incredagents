#!/usr/bin/env bash
# Upscale a source PNG via Fal's clarity-upscaler.
# Sourced from the retired `notebooklm-style-infographics` skill's optional post-pass.
# Usage:
#   ./upscale.sh <input.png> <output.png> [scale=4] [--mode text-safe|detail-strong]
#
# Mode default: text-safe.
#
# TWO MODES — TEXT-SAFE (DEFAULT) AND DETAIL-STRONG
# --------------------------------------------------
# Codified 2026-05-04 after the detail-strong defaults corrupted the wordmark
# "Example Brand" into "Exomple Brond" during a course-banner
# upscale run. The clarity-upscaler treats high-creativity passes as a license
# to reinterpret letterforms as imagery. Two modes are now exposed:
#
#   text-safe (DEFAULT)
#     creativity          = 0.25
#     resemblance         = 0.75
#     guidance_scale      = 4
#     num_inference_steps = 35
#     upscale_factor      = (caller-provided, default 4)
#     Use when the source has small text (wordmarks, eyebrows below ~3% of
#     canvas height, captions) OR a logo. Course banners with the brand
#     wordmark MUST use this mode. Cost: ~$0.04 per upscaled image.
#
#   detail-strong
#     creativity          = 0.6
#     resemblance         = 0.35
#     guidance_scale      = 4
#     num_inference_steps = 35
#     upscale_factor      = (caller-provided, default 4)
#     Use ONLY when the source has NO small text and NO logos — pure
#     illustration, hero scenes, photographic plates. the user-approved verbatim
#     2026-05-04 on text-free imagery: "there we go! that's amazing." Same
#     cost as text-safe (~$0.04 per upscaled image). Detail addition is the
#     ONLY axis on which the modes differ for billing.
#
# Both modes cost the same. The mode choice is a quality decision, not a cost
# decision. When in doubt — text-safe. Wordmarks, eyebrows, and small-text
# typography survive text-safe and break in detail-strong. Detail-strong is
# reserved for imagery without text.

set -euo pipefail

# -----------------------------------------------------------------------------
# Argument parsing — accept positional input/output/scale, plus optional --mode.
# -----------------------------------------------------------------------------

INPUT=""
OUTPUT=""
SCALE="4"
MODE="text-safe"

POSITIONAL=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --mode)
      MODE="${2:?--mode requires a value: text-safe or detail-strong}"
      shift 2
      ;;
    --mode=*)
      MODE="${1#--mode=}"
      shift
      ;;
    -h|--help)
      sed -n '1,40p' "$0"
      exit 0
      ;;
    *)
      POSITIONAL+=("$1")
      shift
      ;;
  esac
done

if [ "${#POSITIONAL[@]}" -lt 2 ]; then
  echo "Usage: upscale.sh <input.png> <output.png> [scale=4] [--mode text-safe|detail-strong]" >&2
  exit 1
fi

INPUT="${POSITIONAL[0]}"
OUTPUT="${POSITIONAL[1]}"
if [ "${#POSITIONAL[@]}" -ge 3 ]; then
  SCALE="${POSITIONAL[2]}"
fi

# Resolve mode-specific params.
case "$MODE" in
  text-safe)
    CREATIVITY="0.25"
    RESEMBLANCE="0.75"
    ;;
  detail-strong)
    CREATIVITY="0.6"
    RESEMBLANCE="0.35"
    ;;
  *)
    echo "ERROR: unknown --mode '$MODE'. Valid values: text-safe, detail-strong." >&2
    exit 1
    ;;
esac
GUIDANCE_SCALE="4"
NUM_INFERENCE_STEPS="35"

echo "Mode: $MODE (creativity=$CREATIVITY, resemblance=$RESEMBLANCE, steps=$NUM_INFERENCE_STEPS, scale=$SCALE)"

if [ -z "${FAL_KEY:-}" ]; then
  if [ -f "$HOME/.claude/.env" ]; then
    set -a; source "$HOME/.claude/.env"; set +a
  fi
fi
if [ -z "${FAL_KEY:-}" ]; then
  echo "FAL_KEY missing — export it or source ~/.claude/.env first" >&2
  exit 1
fi

# 1. Upload the source PNG to Fal storage — single initiate call, capture BOTH the signed PUT url and the public read url from the same response
INIT=$(curl -sS -X POST "https://rest.alpha.fal.ai/storage/upload/initiate" \
  -H "Authorization: Key $FAL_KEY" \
  -H "Content-Type: application/json" \
  -d "$(jq -n --arg ct "image/png" --arg fn "$(basename "$INPUT")" '{content_type:$ct,file_name:$fn}')")
UPLOAD_URL=$(echo "$INIT" | jq -r '.upload_url')
PUBLIC_URL=$(echo "$INIT" | jq -r '.file_url')
[ -z "$UPLOAD_URL" ] || [ "$UPLOAD_URL" = "null" ] && { echo "Upload initiate failed: $INIT" >&2; exit 1; }

curl -sS -X PUT "$UPLOAD_URL" -H "Content-Type: image/png" --data-binary "@$INPUT" >/dev/null
echo "Uploaded source: $PUBLIC_URL"

# 2. Submit to clarity-upscaler queue — params per mode (see header).
SUBMIT=$(curl -sS -X POST "https://queue.fal.run/fal-ai/clarity-upscaler" \
  -H "Authorization: Key $FAL_KEY" \
  -H "Content-Type: application/json" \
  -d "$(jq -n \
        --arg url "$PUBLIC_URL" \
        --argjson scale "$SCALE" \
        --argjson creativity "$CREATIVITY" \
        --argjson resemblance "$RESEMBLANCE" \
        --argjson guidance "$GUIDANCE_SCALE" \
        --argjson steps "$NUM_INFERENCE_STEPS" \
        '{image_url:$url,upscale_factor:$scale,creativity:$creativity,resemblance:$resemblance,guidance_scale:$guidance,num_inference_steps:$steps}')")
RID=$(echo "$SUBMIT" | jq -r .request_id)
[ -z "$RID" ] || [ "$RID" = "null" ] && { echo "Upscale submit failed: $SUBMIT" >&2; exit 1; }
echo "Upscale request: $RID"

# 3. Poll
for i in $(seq 1 60); do
  S=$(curl -sS "https://queue.fal.run/fal-ai/clarity-upscaler/requests/$RID/status" -H "Authorization: Key $FAL_KEY" | jq -r .status)
  echo "Poll $i: $S"
  [ "$S" = "COMPLETED" ] && break
  sleep 5
done

# 4. Download upscaled PNG
URL=$(curl -sS "https://queue.fal.run/fal-ai/clarity-upscaler/requests/$RID" -H "Authorization: Key $FAL_KEY" | jq -r '.image.url')
[ -z "$URL" ] || [ "$URL" = "null" ] && { echo "Upscaled URL missing" >&2; exit 1; }

# Use safe-image.sh download for integrity check
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/safe-image.sh"
safe_download_image "$URL" "$OUTPUT"

echo "Upscaled: $INPUT → $OUTPUT (${SCALE}x, mode=$MODE)"
file "$OUTPUT"
