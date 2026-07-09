---
name: annotate-line-pair
description: "Create a distance annotation for two specific CAD LINE entity IDs from parsed JSON or directly from DXF. Use when an agent is given two LINE IDs, needs one explicit line-pair dimension, or needs to generate JSON and optionally write the result back to DXF in one command."
---

# Annotate Line Pair

## Runtime Requirements

Use an available Python 3 interpreter. Direct DXF input and DXF output require
the `ezdxf` package; if it is missing, ask before installing it with
`python -m pip install ezdxf`.

## Quick Start

Generate one line-pair annotation JSON:

```bash
python scripts/annotate_line_pair.py \
  --input /path/to/parsed_or_source.dxf \
  --line-ids LINE_A LINE_B \
  --output /path/to/line_pair_annotations.json
```

Add `--dxf-output` to render the generated annotation onto a DXF in the same run.

## Workflow

1. Identify the two LINE entity IDs from parsed JSON or source DXF.
2. Run `scripts/annotate_line_pair.py` with both IDs.
3. Check the printed dimension value and side.
4. If `--dxf-output` is provided, confirm the output DXF exists.

## Bundled Dependencies

This skill includes `parse_cad.py` and `json2dxf.py` in `scripts/` because the main script can parse DXF input and can write DXF output directly.

## Resources

- `scripts/annotate_line_pair.py`: Main two-LINE annotation generator.
- `scripts/parse_cad.py`: Supporting DXF parser for direct DXF input.
- `scripts/json2dxf.py`: Supporting renderer when `--dxf-output` is used.
- `references/usage.md`: Parameters, input options, and examples.
