---
name: annotate-vertical-lines
description: "Create distance annotation targets between vertical LINE entities in parsed CAD JSON. Use when an agent needs vertical thickness/spacing dimensions, top/bottom outside dimension lanes, or annotation JSON for vertical line pairs before rendering to DXF."
---

# Annotate Vertical Lines

## Quick Start

Run the bundled script on parsed CAD JSON:

```bash
python scripts/annotate_vertical_lines.py --input /path/to/parsed.json --output /path/to/v_annotations.json
```

## Workflow

1. Ensure the input JSON was produced by `$parse-cad` or has compatible LINE entity fields.
2. Run the script with explicit paths.
3. Check `summary.annotation_target_count` in the output JSON.
4. If expected pairs are missing, rerun with `--include-rejected` and inspect rejection reasons.
5. Render the annotation JSON with `$json-annotations-to-dxf` when a DXF is needed.

## Resources

- `scripts/annotate_vertical_lines.py`: Generates vertical line distance targets.
- `references/usage.md`: Parameters, selection behavior, and rendering examples.
