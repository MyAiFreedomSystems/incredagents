#!/usr/bin/env python3
"""
render-prompts.py — multi-tenant prompt-template renderer.

Reads a brand profile JSON and the canonical prompts/A-prompt-template.md
through prompts/H-prompt-template.md, swaps the user's color names ("terracotta",
"sage green", "mauve", "steel blue", "cream parchment", "rust", "amber",
"plum", "teal", "coral", "slate") with the brand's per-card color labels, and
replaces the wordmark (`/GRAPHICS`, `/graphics`, `GRAPHICS`) with the brand
name. Anti-style strings are appended/replaced from the brand profile.

Style A (NotebookLM-driven) does not have a hex-coded prompt — the canonical
template documents the NotebookLM workflow, so this renderer simply COPIES it
to the brand directory with a brand-note prepended.

DOES NOT modify the canonical prompt templates. Reads, derives, writes to
brands/<slug>/prompts/<X>-prompt-template.md.

Usage:
    python3 lib/render-prompts.py brands/<slug>.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
PROMPTS_DIR = SKILL_DIR / "prompts"
BRANDS_DIR = SKILL_DIR / "brands"

# the user's canonical color-name vocabulary in priority order. Longer phrases
# come first so we don't match "sage" inside "sage green" twice.
BRAND_COLOR_NAMES = [
    "cream parchment",
    "deep terracotta orange",
    "red-orange",
    "terracotta orange",
    "sage green",
    "steel blue",
    "warm terracotta",
    "warm amber",
    "terracotta",
    "mauve",
    "amber",
    "plum",
    "teal",
    "coral",
    "slate",
    "rust",
    "sage",
    "steel",
]

# Map from a the user color name to which card label position should replace it
# in the brand profile. Each entry is a list of fallback profile keys to
# consult in order; first non-empty wins.
COLOR_NAME_TO_CARD_KEY = {
    "cream parchment":         ["background_label"],
    "deep terracotta orange":  ["card_a_label"],
    "red-orange":              ["card_a_label"],
    "terracotta orange":       ["card_a_label"],
    "warm terracotta":         ["card_a_label"],
    "terracotta":              ["card_a_label"],
    "sage green":              ["card_b_label"],
    "sage":                    ["card_b_label"],
    "steel blue":              ["card_c_label"],
    "steel":                   ["card_c_label"],
    "warm amber":              ["card_d_label"],
    "amber":                   ["card_d_label"],
    "mauve":                   ["card_e_label"],
    "plum":                    ["card_e_label"],
    "teal":                    ["card_f_label"],
    "slate":                   ["card_g_label"],
    "rust":                    ["card_g_label", "card_a_label"],
    "coral":                   ["card_h_label"],
}


def load_profile(path: Path) -> dict:
    with path.open() as f:
        return json.load(f)


def looks_like_brand(profile: dict) -> bool:
    c = profile["colors"]
    return c.get("card_a_label", "").lower() == "terracotta"


def swap_color_names(text: str, profile: dict) -> str:
    """Case-insensitive, longest-first swap of the user color names to brand labels."""
    if looks_like_brand(profile):
        return text  # identity for the user; preserves verbatim canonical prompts

    c = profile["colors"]

    def lookup(name_lower: str) -> str | None:
        keys = COLOR_NAME_TO_CARD_KEY.get(name_lower)
        if not keys:
            return None
        for k in keys:
            v = c.get(k, "")
            if v:
                return v
        return None

    # Sort longest names first so multi-word matches consume before single
    # words (e.g. "sage green" before "sage").
    for name in sorted(BRAND_COLOR_NAMES, key=len, reverse=True):
        replacement = lookup(name)
        if not replacement:
            continue
        # Case-insensitive whole-word match. We rebuild capitalization so
        # "Terracotta" → "Coral", "TERRACOTTA" → "CORAL".
        pattern = re.compile(rf"\b{re.escape(name)}\b", flags=re.IGNORECASE)

        def replace(m: re.Match, _r: str = replacement) -> str:
            src = m.group(0)
            if src.isupper():
                return _r.upper()
            if src[0].isupper():
                return _r[:1].upper() + _r[1:]
            return _r

        text = pattern.sub(replace, text)
    return text


def swap_wordmark(text: str, profile: dict) -> str:
    """Swap `/GRAPHICS`, `/graphics`, and bare-token `GRAPHICS` (in titles/headlines)
    with the brand name. Slug-form `/graphics` becomes `/<brand-slug>`.
    Leave verbatim style copy alone (e.g. "Eight Curated Styles, One Skill").
    """
    if profile["name"] == "/graphics":
        return text  # identity for the user

    name = profile["name"]
    slug = profile["slug"]

    # /GRAPHICS in poster headlines (Style H typography)
    text = text.replace('"/GRAPHICS"', f'"{name}"')
    text = text.replace('/GRAPHICS', name)
    # "/graphics" inline reference (Style C hub)
    text = text.replace('"/graphics"', f'"/{slug}"')
    text = text.replace('/graphics', f'/{slug}')
    # Bare GRAPHICS where it stands as the wordmark (Style B title, Style E
    # banner title). We restrict to the quoted-string form to avoid clobbering
    # words like "GRAPHICS skill" in caption text.
    text = re.sub(r'"GRAPHICS"', f'"{name}"', text)
    return text


def swap_anti_style(text: str, profile: dict) -> str:
    if looks_like_brand(profile):
        return text
    new = profile.get("anti_style", "").strip()
    if not new:
        return text
    # Locate the trailing "NOT ..." run inside each canonical prompt and
    # replace with the brand's anti-style block. We match conservatively:
    # any sequence of two or more "NOT <token>," phrases.
    pattern = re.compile(
        r"(NOT [a-z][a-z\- ]*?,\s*){1,5}NOT [a-z][a-z\- ]*?(?=\.|,)",
        flags=re.IGNORECASE,
    )
    return pattern.sub(new, text, count=1)


def render_prompt(letter: str, profile: dict) -> str:
    src = (PROMPTS_DIR / f"{letter}-prompt-template.md").read_text()

    if letter == "A":
        # Style A is NotebookLM-driven. Prepend a brand note; do not transform
        # the body. The NotebookLM style settings are user-configured.
        if looks_like_brand(profile):
            return src
        note = (
            f"<!-- BRAND: {profile['name']} (slug: {profile['slug']}) -->\n"
            f"<!-- Style A is NotebookLM-driven and does not encode brand colors in the prompt. "
            f"Set the NotebookLM style settings (color, font, density) in the NotebookLM UI before generating. -->\n\n"
        )
        return note + src

    out = src
    out = swap_color_names(out, profile)
    out = swap_wordmark(out, profile)
    out = swap_anti_style(out, profile)
    return out


def render(profile_path: Path) -> Path:
    profile = load_profile(profile_path)
    slug = profile["slug"]
    out_dir = BRANDS_DIR / slug / "prompts"
    out_dir.mkdir(parents=True, exist_ok=True)

    written = []
    for letter in "ABCDEFGH":
        rendered = render_prompt(letter, profile)
        out_path = out_dir / f"{letter}-prompt-template.md"
        out_path.write_text(rendered)
        written.append(out_path)
    return out_dir


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("profile", help="Path to brands/<slug>.json")
    args = p.parse_args()

    profile_path = Path(args.profile).resolve()
    if not profile_path.exists():
        print(f"ERROR: profile not found: {profile_path}", file=sys.stderr)
        return 2

    out_dir = render(profile_path)
    print(f"Rendered 8 prompts to: {out_dir}/")
    for f in sorted(out_dir.iterdir()):
        print(f"  - {f.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
