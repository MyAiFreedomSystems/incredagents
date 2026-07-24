#!/usr/bin/env bash
#
# ask-dimensions.sh — interactive (or non-interactive) dimensions picker for /graphics.
#
# Purpose
#   The /graphics skill MUST ask the user for output dimensions before any
#   image-generation API call. This script is the canonical interface. It
#   prints a numbered preset menu, captures the user's choice, and outputs
#   three KEY=VALUE lines to stdout for the calling agent to parse:
#
#       WIDTH=<integer>
#       HEIGHT=<integer>
#       MAX_LONG_EDGE=<integer>
#
#   MAX_LONG_EDGE is the value to pass to the optimize / resize step's
#   `--width` (or equivalent) argument. For vertical formats it equals the
#   HEIGHT; for landscape and square formats it equals the WIDTH.
#
# Modes
#   Interactive (default):
#       bash ask-dimensions.sh
#
#   Non-interactive (skip prompt; use a named preset):
#       bash ask-dimensions.sh --non-interactive --preset 1
#
# Why this exists
#   Previous failure mode: an agent shipped 2000-pixel banners when the user
#   wanted 1000-pixel banners, because the agent assumed the Skool standard
#   without asking. This script removes that ambiguity. No defaults are ever
#   assumed silently.
#
# Generic by design
#   Refers to "the user" throughout. This script is invoked by any agent for
#   any user of the /graphics skill — never name a specific person here.
#
# Output contract
#   On success: prints exactly three lines to stdout and exits 0.
#       WIDTH=<int>
#       HEIGHT=<int>
#       MAX_LONG_EDGE=<int>
#   On error: prints a diagnostic to stderr and exits non-zero.

set -euo pipefail

# -------------------- preset table --------------------
# Each preset: label | width | height | max_long_edge
# MAX_LONG_EDGE is the dimension passed to the optimize step's --width arg.
# For vertical formats (Story / Reels) MAX_LONG_EDGE equals HEIGHT.

PRESET_LABELS=(
  "Skool module banner (16:9, web-optimized)        - 1000 x 558"
  "Open Graph / social preview (1.91:1)              - 1200 x 628"
  "YouTube thumbnail (16:9)                          - 1280 x 720"
  "YouTube channel banner (16:9 wide)                - 2560 x 1440"
  "Instagram post (square)                           - 1080 x 1080"
  "Instagram story / Reels (9:16 vertical)           - 1080 x 1920"
  "LinkedIn post image (1.91:1)                      - 1200 x 627"
  "Print / hi-res deck (no max edge)                 - keep upscaled"
)

# Width / Height / Max-long-edge per preset (parallel arrays, 1-indexed via offset).
PRESET_WIDTHS=(1000 1200 1280 2560 1080 1080 1200 4096)
PRESET_HEIGHTS=(558 628 720 1440 1080 1920 627 4096)
PRESET_LONG_EDGES=(1000 1200 1280 2560 1080 1920 1200 4096)

# -------------------- argument parsing --------------------

NON_INTERACTIVE=0
PRESET_ARG=""

while [ $# -gt 0 ]; do
  case "$1" in
    --non-interactive)
      NON_INTERACTIVE=1
      shift
      ;;
    --preset)
      PRESET_ARG="${2:-}"
      shift 2
      ;;
    --preset=*)
      PRESET_ARG="${1#--preset=}"
      shift
      ;;
    -h|--help)
      cat <<'HELP'
ask-dimensions.sh — ask the user what dimensions to generate at.

Usage:
  bash ask-dimensions.sh                              # interactive
  bash ask-dimensions.sh --non-interactive --preset N # batch mode

Output (always 3 lines on stdout):
  WIDTH=<int>
  HEIGHT=<int>
  MAX_LONG_EDGE=<int>

Presets 1-8 are platform deliverables; 9 is custom (interactive only).
HELP
      exit 0
      ;;
    *)
      echo "ask-dimensions.sh: unrecognized argument: $1" >&2
      exit 2
      ;;
  esac
done

# -------------------- helper: output a preset --------------------

emit_preset() {
  local idx="$1"
  # 1-based -> 0-based array index
  local zi=$((idx - 1))
  if [ "$zi" -lt 0 ] || [ "$zi" -ge "${#PRESET_WIDTHS[@]}" ]; then
    echo "ask-dimensions.sh: preset $idx out of range (1-${#PRESET_WIDTHS[@]})" >&2
    exit 3
  fi
  echo "WIDTH=${PRESET_WIDTHS[$zi]}"
  echo "HEIGHT=${PRESET_HEIGHTS[$zi]}"
  echo "MAX_LONG_EDGE=${PRESET_LONG_EDGES[$zi]}"
}

# -------------------- non-interactive path --------------------

if [ "$NON_INTERACTIVE" -eq 1 ]; then
  if [ -z "$PRESET_ARG" ]; then
    echo "ask-dimensions.sh: --non-interactive requires --preset N" >&2
    exit 2
  fi
  if ! [[ "$PRESET_ARG" =~ ^[0-9]+$ ]]; then
    echo "ask-dimensions.sh: --preset must be an integer (got '$PRESET_ARG')" >&2
    exit 2
  fi
  emit_preset "$PRESET_ARG"
  exit 0
fi

# -------------------- interactive path --------------------

# All prompts go to stderr so stdout stays clean for the parseable output.
{
  echo
  echo "What dimensions do you need for the finished image?"
  echo
  echo "Common deliverable dimensions:"
  for i in "${!PRESET_LABELS[@]}"; do
    n=$((i + 1))
    printf "  %d. %s\n" "$n" "${PRESET_LABELS[$i]}"
  done
  echo "  9. Custom - the user types the exact dimensions"
  echo
} >&2

read -r -p "Enter your choice (1-9): " CHOICE

if ! [[ "$CHOICE" =~ ^[1-9]$ ]]; then
  echo "ask-dimensions.sh: invalid choice '$CHOICE' (must be 1-9)" >&2
  exit 4
fi

if [ "$CHOICE" -le 8 ]; then
  emit_preset "$CHOICE"
  exit 0
fi

# Custom path (option 9).
{
  echo
  echo "Custom dimensions. Enter positive integers, max 8192 per side."
} >&2

read -r -p "Width (pixels): " W
read -r -p "Height (pixels): " H

if ! [[ "$W" =~ ^[0-9]+$ ]] || [ "$W" -le 0 ] || [ "$W" -gt 8192 ]; then
  echo "ask-dimensions.sh: invalid width '$W' (must be 1-8192)" >&2
  exit 5
fi

if ! [[ "$H" =~ ^[0-9]+$ ]] || [ "$H" -le 0 ] || [ "$H" -gt 8192 ]; then
  echo "ask-dimensions.sh: invalid height '$H' (must be 1-8192)" >&2
  exit 5
fi

# Max long edge = max(W, H)
if [ "$W" -ge "$H" ]; then
  MLE="$W"
else
  MLE="$H"
fi

echo "WIDTH=$W"
echo "HEIGHT=$H"
echo "MAX_LONG_EDGE=$MLE"
exit 0
