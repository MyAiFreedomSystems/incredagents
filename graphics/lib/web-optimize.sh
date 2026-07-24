#!/usr/bin/env bash
# Web-optimize a generated PNG: resize to target max dimension, compress to WebP/JPEG.
# Output is the same path with `-web.<ext>` suffix; original PNG stays for archive.
#
# Usage: ./web-optimize.sh <input.png> [max-dimension=1600] [format=webp]
#
# Sourced from the original course-banners and infographic web-delivery patterns.
# Targets: <500KB for full-size web hero, <200KB for thumbnails, <100KB for social-share preview.

set -euo pipefail

INPUT="${1:?Usage: web-optimize.sh <input.png> [max-dim=1600] [format=webp]}"
MAX_DIM="${2:-1600}"
FORMAT="${3:-webp}"

if [ ! -f "$INPUT" ]; then
  echo "Input missing: $INPUT" >&2
  exit 1
fi

BASE="${INPUT%.*}"
OUTPUT="${BASE}-web.${FORMAT}"

# Use Python with Pillow — same library the safe pipeline uses for verify_image.py
python3 - "$INPUT" "$OUTPUT" "$MAX_DIM" "$FORMAT" <<'PYEOF'
import sys, os
from PIL import Image

src, dst, max_dim, fmt = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4].lower()

img = Image.open(src)
w, h = img.size

# Resize if larger than max_dim on the long edge
if max(w, h) > max_dim:
    img.thumbnail((max_dim, max_dim), Image.LANCZOS)
    print(f"Resized {w}x{h} → {img.size[0]}x{img.size[1]} (long edge {max_dim})")
else:
    print(f"No resize needed ({w}x{h} ≤ {max_dim})")

# Convert mode if needed
if fmt in ("jpeg", "jpg"):
    if img.mode != "RGB":
        img = img.convert("RGB")
    img.save(dst, "JPEG", quality=85, optimize=True, progressive=True)
elif fmt == "webp":
    img.save(dst, "WEBP", quality=82, method=6)
elif fmt == "png":
    img.save(dst, "PNG", optimize=True)
else:
    print(f"Unsupported format: {fmt}", file=sys.stderr)
    sys.exit(1)

orig_size = os.path.getsize(src)
new_size = os.path.getsize(dst)
print(f"Optimized: {orig_size//1024}KB → {new_size//1024}KB ({100*new_size//orig_size}%)")
print(f"Output: {dst}")
PYEOF
