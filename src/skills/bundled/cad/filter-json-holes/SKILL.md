---
name: filter-json-holes
description: "Detect holes and hole-center reference dimensions from parsed CAD JSON. Use when an agent needs to identify circular holes, suppress repeated circular-array satellites, generate hole annotation JSON, or prepare hole annotations for rendering back to DXF."
---

# Filter JSON Holes

## Quick Start

Use `scripts/filter_json_holes.py` on parsed CAD JSON produced by `$parse-cad`.

```bash
python scripts/filter_json_holes.py --input /path/to/parsed.json --output /path/to/hole_annotations.json
```

## Workflow

1. Start from parsed CAD JSON containing circle/arc geometry and part bounds.
2. Run the script with explicit `--input` and `--output` paths.
3. Review the printed annotation count and output JSON.
4. Render the result with `$json-annotations-to-dxf` when the user needs a DXF deliverable.

## Tuning

Use tolerances only when the default grouping misses valid holes or over-groups unrelated circles. Read `references/usage.md` before changing center, radius, or circular-array parameters.

## Resources

- `scripts/filter_json_holes.py`: Hole feature detection and hole annotation generator.
- `references/usage.md`: Parameters, output shape, and rendering guidance.
