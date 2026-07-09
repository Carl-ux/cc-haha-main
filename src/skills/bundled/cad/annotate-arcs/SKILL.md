---
name: annotate-arcs
description: "Create radius, diameter, arc-length, and optional circle diameter annotation targets from ARC/CIRCLE entities in parsed CAD JSON. Use when an agent needs fillet radius annotations, representative arc dimensions, duplicate-radius control, or arc annotation JSON before rendering to DXF."
---

# Annotate Arcs

## Quick Start

Run the script on parsed CAD JSON:

```bash
python scripts/annotate_arcs.py --input /path/to/parsed.json --output /path/to/arc_annotations.json
```

## Workflow

1. Start from parsed CAD JSON containing ARC entities, and optionally CIRCLE entities.
2. Use the default `--strategy fillet` for representative contour fillets.
3. Use `--strategy all` only when the user asks to annotate every qualifying arc.
4. Review the summary counts for radius, diameter, arc-length, and corner-to-top targets.
5. Render with `$json-annotations-to-dxf` when a DXF deliverable is required.

## Tuning

Arc selection is parameter-rich. Read `references/usage.md` before changing radius thresholds, duplicate handling, leader spacing, or dimension intent.

## Resources

- `scripts/annotate_arcs.py`: Generates arc/circle annotation targets.
- `scripts/annotate_vertical_lines.py`: Supporting shared geometry/color utilities imported by the arc script.
- `references/usage.md`: Strategy, important parameters, output modes, and rendering examples.
