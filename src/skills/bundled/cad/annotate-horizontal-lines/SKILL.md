---
name: annotate-horizontal-lines
description: "Create distance annotation targets between horizontal LINE entities in parsed CAD JSON. Use when an agent needs horizontal thickness/spacing dimensions, right/left outside dimension lanes, or annotation JSON for horizontal line pairs before rendering to DXF."
---

# Annotate Horizontal Lines

## Quick Start

Run the bundled script on parsed CAD JSON:

```bash
python scripts/annotate_horizontal_lines.py --input /path/to/parsed.json --output /path/to/h_annotations.json
```

## Workflow

1. Ensure the input JSON was produced by `$parse-cad` or has compatible LINE entity fields.
2. Run the script with explicit paths.
3. Check `summary.annotation_target_count` in the output JSON.
4. If expected pairs are missing, rerun with `--include-rejected` and inspect rejection reasons.
5. Render the annotation JSON with `$json-annotations-to-dxf` when a DXF is needed.

## Resources

- `scripts/annotate_horizontal_lines.py`: Generates horizontal line distance targets.
- `scripts/annotate_vertical_lines.py`: Supporting shared geometry/color utilities imported by the horizontal script.
- `references/usage.md`: Parameters, selection behavior, and rendering examples.
