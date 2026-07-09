# Annotate Arcs Usage

## Purpose

Create annotation targets for ARC geometry in parsed CAD JSON. Targets may render as radius, diameter, arc length, or legacy corner-to-top dimensions.

The skill bundles `annotate_vertical_lines.py` because the arc script imports shared entity, color, bbox, rounding, and formatting helpers from it.

## Command

```bash
python scripts/annotate_arcs.py \
  --input /path/to/parsed.json \
  --output /path/to/arc_annotations.json
```

## Selection Arguments

- `--strategy fillet`: Select representative contour fillets.
- `--strategy all`: Annotate every qualifying white ARC.
- `--min-radius`: Suppress arcs below this radius.
- `--max-radius`: Absolute maximum radius.
- `--max-radius-ratio`: Maximum radius as part-bbox diagonal fraction when `--max-radius` is omitted.
- `--max-sweep`: Suppress large sweep arcs in fillet mode.
- `--allow-duplicate-radius`: Keep multiple selected arcs with the same displayed radius.
- `--allow-missing-color`: Treat missing color fields as white.
- `--include-circles`: Also create diameter targets for CIRCLE entities; leave off when hole annotations already cover circles.
- `--include-rejected`: Write suppressed candidates and reasons.

## Layout and Text Arguments

- `--radius-precision`: Decimal places for R/Phi/arc length text and duplicate grouping.
- `--base-offset`: Short leader length beyond the arc point.
- `--text-gap`: Gap between leader endpoint and radius text.
- `--min-text-gap`: Fan out dense labels.
- `--cluster-angle-step`: Angle step for dense arc label spreading.
- `--dimension-intent`: `auto`, `radius`, `diameter`, or `arc_length`.

## Output

The JSON includes `metadata`, `summary`, `part`, and `annotation_targets`. Common `dimension_mode` values are `ARC_RADIUS`, `ARC_DIAMETER`, `ARC_LENGTH`, and `ARC_CORNER_TO_TOP`.

## Rendering

```bash
python ../json-annotations-to-dxf/scripts/json2dxf.py \
  --input /path/to/arc_annotations.json \
  --dxf-input /path/to/source.dxf \
  --output /path/to/arc_annotations.dxf
```
