# Filter JSON Holes Usage

## Purpose

Build hole annotations from parsed CAD entity JSON. The script groups circular geometry, classifies part boundaries, detects circular arrays, and emits hole-center reference annotations.

## Command

```bash
python scripts/filter_json_holes.py \
  --input /path/to/parsed.json \
  --output /path/to/hole_annotations.json
```

## Common Arguments

- `--input`: Parsed entity JSON path.
- `--output`: Annotation JSON path.
- `--center-tol`: Concentric center tolerance.
- `--radius-tol`: Radius grouping tolerance.
- `--outer-tol`: Boundary bbox touch tolerance.
- `--array-distance-tol`: Circular array radius tolerance.
- `--array-min-count`: Minimum satellite holes for circular array detection.
- `--ring-max-angular-gap`: Maximum angular gap for a full circular array candidate.
- `--reference-mode`: `upper_right_for_upper_half` or `quadrant`.

## Output

The JSON includes:

- `metadata`: Source metadata and parameters.
- `part`: Overall part bounds.
- `holes`: Detected hole feature records.
- `annotations`: Hole callouts and reference dimensions consumable by `json2dxf.py`.

## Downstream

Render with:

```bash
python ../json-annotations-to-dxf/scripts/json2dxf.py \
  --input /path/to/hole_annotations.json \
  --dxf-input /path/to/source.dxf \
  --output /path/to/hole_annotations.dxf
```

Use absolute paths when invoking another skill's script from outside its folder.
