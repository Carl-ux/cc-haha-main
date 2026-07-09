# JSON Annotations to DXF Usage

## Purpose

Write generated annotation JSON back into a DXF. The script supports hole callouts/dimensions, structured `±` tolerance text, and line or arc `annotation_targets`.

## Single Input

```bash
python scripts/json2dxf.py \
  --input /path/to/hole_annotations.json \
  --dxf-input /path/to/source.dxf \
  --output /path/to/annotated.dxf
```

## Multiple Inputs

```bash
python scripts/json2dxf.py \
  --input /path/to/hole_annotations.json /path/to/h_annotations.json /path/to/v_annotations.json /path/to/arc_annotations.json \
  --dxf-input /path/to/source.dxf \
  --output /path/to/annotated_total.dxf \
  --merged-output /path/to/merged_annotations.json
```

## Arguments

- `--input`: One or more annotation JSON paths.
- `--dxf-input`: Base DXF path. If omitted, the script tries metadata-derived source paths.
- `--output`: Output DXF path.
- `--merged-output`: Optional combined annotation JSON path for inspection.
- `--scale`: Dimension value scale. It affects dimension text values, not geometry, text size, arrows, or offsets.

## Supported JSON Shapes

- `annotations`: Hole center callouts and hole reference dimensions.
- `annotation_targets`: Horizontal/vertical line, line-pair, radius, diameter, arc-length, and corner-to-top targets.
- Tolerance-enriched items: `dimension_text`, `tolerance_annotation_value`, `general_tolerance`, and grouped-hole `diameter_tolerances`.

## Merge Behavior

Multiple input JSON files are merged before rendering. Duplicate hole dimensions and duplicate annotation targets are de-duplicated by geometry/value signatures. Inputs from different source DXF filenames may be rejected to prevent accidental cross-drawing merges.
