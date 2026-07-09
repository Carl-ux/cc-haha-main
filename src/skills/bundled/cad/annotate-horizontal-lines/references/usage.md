# Annotate Horizontal Lines Usage

## Purpose

Create dimension targets for distances between qualifying horizontal LINE entities. The script focuses on white horizontal lines by default and lays dimensions outside the part bbox.

The skill bundles `annotate_vertical_lines.py` because the horizontal script imports shared geometry and color helpers from it.

## Command

```bash
python scripts/annotate_horizontal_lines.py \
  --input /path/to/parsed.json \
  --output /path/to/h_annotations.json
```

## Key Arguments

- `--horizontal-tol`: Y tolerance for recognizing horizontal LINE entities.
- `--same-edge-gap`: Maximum y distance treated as thickness between two horizontal rows.
- `--topology-gap`: X interval or endpoint gap used to validate direct thickness pairs.
- `--min-dimension`: Suppress pairs below this y distance.
- `--annotation-value-gap`: Near-duplicate dimension value suppression threshold.
- `--min-line-length`: Minimum source horizontal line length.
- `--base-offset`: First dimension projection offset right of the part bbox.
- `--lane-gap`: Gap between generated dimension lanes.
- `--allow-missing-color`: Treat missing color fields as white for legacy JSON.
- `--include-rejected`: Include rejected candidate pairs and reasons in the output JSON.

## Output

The JSON includes `metadata`, `summary`, `part`, and `annotation_targets`. Each selected target uses `dimension_mode: HORIZONTAL_LINE_DISTANCE` and includes source line IDs, dimension value, dimension side, base point, line endpoints, and text.

## Rendering

```bash
python ../json-annotations-to-dxf/scripts/json2dxf.py \
  --input /path/to/h_annotations.json \
  --dxf-input /path/to/source.dxf \
  --output /path/to/h_annotations.dxf
```
