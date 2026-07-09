# Parse CAD Usage

## Purpose

Convert a DXF drawing into a JSON document that downstream CAD annotation scripts can consume.

## Command

```bash
python scripts/parse_cad.py \
  --input /path/to/drawing.dxf \
  --output /path/to/parsed.json
```

## Arguments

- `--input`: Input DXF drawing path.
- `--output`: Output JSON path. Parent directories are created automatically.

## Output

The script writes formatted UTF-8 JSON. The document includes:

- `metadata`: Source filename/path and parser information.
- `entities`: Parsed CAD entities such as LINE, ARC, CIRCLE, POLYLINE, LWPOLYLINE, and TEXT when present.
- Geometry details such as endpoints, centers, radii, layers, colors, and bounding boxes where available.

## Notes for Agents

- Run this before annotation scripts when only a DXF is available.
- Keep the parsed JSON next to other generated annotation JSON files so later merge/render steps can find related artifacts.
- If parsing fails, check that the file is a valid DXF and that `ezdxf` is installed in the active Python environment.
