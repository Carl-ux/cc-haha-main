# Annotate Vertical Lines Usage

## Purpose

Create dimension targets for distances between qualifying vertical LINE entities. The script focuses on white vertical lines by default and lays dimensions outside the part bbox.

## Command

```bash
python scripts/annotate_vertical_lines.py \
  --input /path/to/parsed.json \
  --output /path/to/v_annotations.json
```

## Key Arguments

- `--vertical-tol`: X tolerance for recognizing vertical LINE entities.
- `--same-edge-gap`: Maximum x distance treated as thickness between two vertical columns.
- `--topology-gap`: Y interval or endpoint gap used to validate direct thickness pairs.
- `--min-dimension`: Suppress pairs below this x distance.
- `--annotation-value-gap`: Near-duplicate dimension value suppression threshold.
- `--min-line-length`: Minimum source vertical line length.
- `--base-offset`: First dimension projection offset above the part bbox.
- `--lane-gap`: Gap between generated dimension lanes.
- `--allow-missing-color`: Treat missing color fields as white for legacy JSON.
- `--include-rejected`: Include rejected candidate pairs and reasons in the output JSON.

## Output

The JSON includes `metadata`, `summary`, `part`, and `annotation_targets`. Each selected target uses `dimension_mode: VERTICAL_LINE_DISTANCE` and includes source line IDs, dimension value, dimension side, base point, line endpoints, and text.

## Rendering

```bash
python ../json-annotations-to-dxf/scripts/json2dxf.py \
  --input /path/to/v_annotations.json \
  --dxf-input /path/to/source.dxf \
  --output /path/to/v_annotations.dxf
```
