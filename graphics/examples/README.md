# Graphics Examples Folder

This folder holds the canonical example PNG for each of the eight `/graphics` styles. The example brief at `~/.claude/skills/graphics/example-brief.html` references these images so the user can pick a style by looking, not by reading prose.

## Naming convention

One canonical example per style, named by the style letter:

```
A-example.png    Card grid (5 cards in 3+2)        Style A
B-example.png    Central metaphor hero              Style B  ⚠ prompt repair pending
C-example.png    Wheel hub-and-spoke                Style C
D-example.png    Isometric pillars                  Style D
E-example.png    Course banner                      Style E
F-example.png    Whiteboard explainer slide         Style F
G-example.png    Technical diagram                  Style G
H-example.png    Typography image                   Style H
```

## Status

Examples are not yet generated. Until each PNG lands here, the example brief renders a placeholder gradient where the image would appear. The brief continues to function for picking — the description, decision controls, and Copy My Answers behavior all work — only the visual reference card image is missing.

## How examples get generated

Each example is produced by running the corresponding style recipe (in `~/.claude/skills/graphics/styles/<letter>-*.md`) against a representative subject. The chosen subjects should:

1. Show the style's strengths cleanly (e.g. card grid example shows a 5-card lesson; banner example shows a complete branded course banner; typography example shows legible in-image text).
2. Use the user's vibrant palette default unless the style locks its own palette (Style A, C, D, F use locked palettes; Style E uses brand gradients; Styles B, G, H accept the chosen palette).
3. Be production-quality, not throw-away tests.

## When updating examples

Replace the file in place with the same name. The HTML brief references the file by name, so a swap is enough — no HTML edits required.

Created 2026-04-30
