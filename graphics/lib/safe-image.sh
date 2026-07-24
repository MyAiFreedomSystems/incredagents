#!/usr/bin/env bash
# safe-image.sh — canonical image generation/download/output primitives.
# Source from any project script:
#   source ~/.claude/skills/image-pipeline/lib/safe-image.sh
#
# All functions print human-readable progress to stderr and machine-friendly
# values to stdout. Hard-fail on any integrity problem; never produce a
# corrupt file silently.

set -uo pipefail

ICLOUD_ROOT="$HOME/Library/Mobile Documents/com~apple~CloudDocs/graphics-output"

# ─── verify_image path ─────────────────────────────────────────────────────────
# Returns 0 if file ends with valid end-of-image marker (PNG IEND or JPEG FFD9),
# 1 if truncated/missing/unsupported. Delegates to a standalone Python script
# so behavior is identical under bash and zsh (heredocs in sourced functions
# are unreliable across shells).
verify_image() {
  /usr/bin/env python3 "$HOME/.claude/skills/graphics/lib/verify_image.py" "$1"
}

# Aliases for clarity at call sites — same implementation.
verify_png() { verify_image "$1"; }
verify_jpeg() { verify_image "$1"; }

# ─── safe_download_image url output_path ───────────────────────────────────────
# curl with --fail --retry, then byte-level integrity verification.
# Re-attempts up to 3 times on integrity failure (CDN may serve a fresh copy).
safe_download_image() {
  local url="$1"
  local out="$2"
  local attempts=0
  local max_attempts=3
  while (( attempts < max_attempts )); do
    attempts=$((attempts + 1))
    echo "safe_download_image: attempt $attempts → $out" >&2
    if curl --fail --retry 3 --retry-delay 2 --max-time 60 -sSL -o "$out" "$url"; then
      if verify_image "$out"; then
        local bytes
        bytes=$(stat -f %z "$out" 2>/dev/null || stat -c %s "$out" 2>/dev/null)
        echo "safe_download_image: OK ($bytes bytes)" >&2
        echo "$out"
        return 0
      else
        echo "safe_download_image: integrity check failed, retrying" >&2
        rm -f "$out"
      fi
    else
      echo "safe_download_image: curl failed on attempt $attempts" >&2
    fi
    sleep 2
  done
  echo "safe_download_image: GAVE UP after $max_attempts attempts on $url" >&2
  return 1
}

# ─── pipeline_init project_dir skill label → echoes run dir path ───────────────
# Creates <project>/output/<skill>/run-<YYYY-MM-DD>_<label>/ and returns its path.
# Never overwrites: if folder exists, appends -2, -3, ... until unique.
pipeline_init() {
  local project_dir="$1"
  local skill="$2"
  local label="$3"
  local date_str
  date_str=$(date +%Y-%m-%d)
  local base="$project_dir/output/$skill/run-${date_str}_${label}"
  local target="$base"
  local n=2
  while [[ -d "$target" ]]; do
    target="${base}-${n}"
    n=$((n + 1))
  done
  mkdir -p "$target"
  echo "$target"
}

# ─── _build_gallery project_dir skill ──────────────────────────────────────────
# Walks every run folder and emits a single self-contained index.html using the
# template at templates/gallery.html. Inlines image paths as relative URLs.
_build_gallery() {
  local project_dir="$1"
  local skill="$2"
  local skill_root="$project_dir/output/$skill"
  local template="$HOME/.claude/skills/image-pipeline/templates/gallery.html"
  [[ -d "$skill_root" ]] || { echo "_build_gallery: no output dir at $skill_root" >&2; return 1; }
  [[ -f "$template" ]] || { echo "_build_gallery: template missing at $template" >&2; return 1; }

  # Build the run cards as JSON so the template can iterate.
  local manifest_json
  manifest_json=$(python3 - "$skill_root" <<'PY'
import json, os, sys, glob
root = sys.argv[1]
runs = []
for run_dir in sorted(glob.glob(os.path.join(root, "run-*")), reverse=True):
    name = os.path.basename(run_dir)
    images = sorted(
        [os.path.relpath(p, root) for p in glob.glob(os.path.join(run_dir, "*.png"))
         + glob.glob(os.path.join(run_dir, "*.jpg"))
         + glob.glob(os.path.join(run_dir, "*.jpeg"))]
    )
    # filter out anything tagged BROKEN
    images = [i for i in images if "BROKEN" not in i]
    prompt_summary = ""
    pj = os.path.join(run_dir, "prompt.json")
    if os.path.exists(pj):
        try:
            with open(pj) as f:
                p = json.load(f)
            prompt_summary = (p.get("prompt") or p.get("header_title", {}).get("text") or json.dumps(p))[:240]
        except Exception:
            pass
    runs.append({"name": name, "images": images, "prompt": prompt_summary})
print(json.dumps({"runs": runs, "skill": os.path.basename(root)}))
PY
)

  # Inject the manifest into the template.
  python3 - "$template" "$manifest_json" "$skill_root/index.html" <<'PY'
import sys, json, html
template_path, manifest_json, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
with open(template_path) as f:
    tpl = f.read()
data = json.loads(manifest_json)
out = tpl.replace("{{SKILL_NAME}}", html.escape(data["skill"]))
out = out.replace("{{MANIFEST_JSON}}", json.dumps(data))
with open(out_path, "w") as f:
    f.write(out)
print(out_path)
PY
}

# ─── _publish_to_icloud project_name skill_root ────────────────────────────────
# rsyncs the skill output folder into iCloud Drive so it's visible from the
# Files app on the user's iPhone. iCloud does NOT follow symlinks — must be a copy.
_publish_to_icloud() {
  local project_name="$1"
  local skill_root="$2"
  local target="$ICLOUD_ROOT/$project_name/$(basename "$skill_root")"
  mkdir -p "$target"
  # NO --delete: the user runs multiple parallel Claude sessions writing to the
  # same output/ folder. --delete would race-condition-destroy whatever the
  # other session just wrote. Adds-only sync trades orphaned-files-on-rename
  # for never-losing-anyone's-work. Right tradeoff.
  rsync -a "$skill_root/" "$target/"
  echo "$target"
}

# ─── pipeline_publish project_dir skill ───────────────────────────────────────
# Builds the gallery, syncs to iCloud, opens the local gallery in default browser.
# Call this after every generation run.
pipeline_publish() {
  local project_dir="$1"
  local skill="$2"
  local project_name
  project_name=$(basename "$project_dir")
  local skill_root="$project_dir/output/$skill"

  echo "pipeline_publish: building gallery for $skill" >&2
  _build_gallery "$project_dir" "$skill" >/dev/null

  echo "pipeline_publish: syncing to iCloud → Files app on iPhone" >&2
  local icloud_path
  icloud_path=$(_publish_to_icloud "$project_name" "$skill_root")

  echo "pipeline_publish: opening gallery in browser" >&2
  open "$skill_root/index.html"

  echo "" >&2
  echo "✓ Gallery: $skill_root/index.html" >&2
  echo "✓ Phone:   Files app → iCloud Drive → graphics-output → $project_name → $skill" >&2
  echo "" >&2
}
