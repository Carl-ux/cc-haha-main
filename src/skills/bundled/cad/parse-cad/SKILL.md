---
name: parse-cad
description: "Parse DXF CAD drawings into structured geometry and topology JSON. Use when an agent needs to inspect DXF entities, prepare parsed CAD JSON for downstream hole/line/arc annotation skills, or extract LINE/ARC/CIRCLE metadata from a CAD drawing."
---

# Parse CAD

## Runtime Requirements

Use an available Python 3 interpreter. This skill requires the `ezdxf` package;
if it is missing, ask before installing it with `python -m pip install ezdxf`.

## Quick Start

Use `scripts/parse_cad.py` to convert a DXF file into JSON.

```bash
python scripts/parse_cad.py --input /path/to/input.dxf --output /path/to/output.json
```

Always pass explicit absolute or project-relative paths; the script defaults are sample project paths and may not match the user's file.

## Workflow

1. Confirm the input is a `.dxf` file and that Python can import `ezdxf`.
2. Run `scripts/parse_cad.py` with `--input` and `--output`.
3. Inspect the command summary and verify the output JSON exists.
4. Pass the JSON to annotation skills such as `$filter-json-holes`, `$annotate-horizontal-lines`, `$annotate-vertical-lines`, or `$annotate-arcs`.

## Resources

- `scripts/parse_cad.py`: DXF parser that emits CAD entities, bounding boxes, and topology hints.
- `references/usage.md`: Detailed CLI usage, output expectations, and downstream pipeline notes.
