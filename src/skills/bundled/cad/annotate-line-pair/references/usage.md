# Annotate Line Pair Usage

## Purpose

Generate exactly one distance annotation target between two LINE entities. The input may be parsed CAD JSON or a DXF file. When a DXF is supplied, the bundled parser is used first.

## JSON Output Command

```bash
python scripts/annotate_line_pair.py \
  --input /path/to/parsed.json \
  --line-ids LINE_A LINE_B \
  --output /path/to/line_pair_annotations.json
```

## Direct DXF Output Command

```bash
python scripts/annotate_line_pair.py \
  --input /path/to/source.dxf \
  --line-ids LINE_A LINE_B \
  --output /path/to/line_pair_annotations.json \
  --dxf-output /path/to/line_pair_annotations.dxf \
  --scale 1.0
```

Use `--dxf-input` if the JSON input came from a different path than the desired DXF base drawing.

## Arguments

- `--input`: CAD JSON or DXF path.
- `--line-ids LINE_A LINE_B`: Two LINE entity IDs.
- `--output`: Annotation JSON path.
- `--base-offset`: Dimension line offset from part bbox.
- `--parallel-tol`: Cross-product tolerance for parallel detection.
- `--topology-tol`: Geometric tolerance for overlap/touch/zero-distance checks.
- `--dxf-input`: DXF base drawing path when rendering.
- `--dxf-output`: Optional DXF output path.
- `--scale`: Dimension value scale for DXF text.

## Output

The JSON includes one `annotation_targets` item with `dimension_mode: LINE_PAIR_DISTANCE`. If the lines touch or have effectively zero distance, the target is suppressed with `selected_for_annotation: false`.
