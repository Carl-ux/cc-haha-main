---
name: json-annotations-to-dxf
description: "Render CAD annotation JSON, including structured general-tolerance text, back onto a DXF drawing. Use when an agent has hole annotations, tolerance-enriched hole dimensions, horizontal/vertical/line-pair targets, arc annotations, or selected annotation JSON files that must be merged and written to one DXF."
---

# JSON Annotations to DXF

## Runtime Requirements

Use an available Python 3 interpreter. This skill requires the `ezdxf` package;
if it is missing, ask before installing it with `python -m pip install ezdxf`.

## Quick Start

Render one or more annotation JSON files onto a DXF:

```bash
python scripts/json2dxf.py \
  --input /path/to/hole_annotations.json /path/to/v_annotations.json /path/to/arc_annotations.json \
  --dxf-input /path/to/source.dxf \
  --output /path/to/annotated.dxf
```

## Workflow

1. Collect only the annotation JSON files requested by the user from hole, line, arc, or tolerance skills.
2. Use the original source DXF as `--dxf-input` unless the JSON metadata reliably points to it.
3. Pass multiple `--input` paths when annotations should appear in the same DXF.
4. Preserve `dimension_text`, `tolerance_annotation_value`, `general_tolerance`, and hole `diameter_tolerances` when rendering tolerance-enriched JSON.
5. Use `--merged-output` when you need to inspect the combined and laid-out annotation JSON.
6. Verify the output DXF was written and review console counts.

## Resources

- `scripts/json2dxf.py`: Annotation renderer and JSON merger.
- `references/usage.md`: Supported annotation documents, merge behavior, and examples.
