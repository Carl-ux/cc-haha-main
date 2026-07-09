---
name: merge-dxf
description: "Merge two DXF files into one output DXF with overlay, side-by-side, stacked, or custom translated placement. Use when an agent needs to combine annotated drawings, place one DXF relative to another, or produce a single DXF deliverable from two source drawings."
---

# Merge DXF

## Runtime Requirements

Use an available Python 3 interpreter. This skill requires the `ezdxf` package;
if it is missing, ask before installing it with `python -m pip install ezdxf`.

## Quick Start

Merge two DXF files:

```bash
python scripts/merge_dxf.py \
  --first /path/to/base.dxf \
  --second /path/to/imported.dxf \
  --output /path/to/merged.dxf \
  --layout right \
  --gap 20
```

## Workflow

1. Choose the first DXF as the base document.
2. Choose how to place the second DXF: `overlay`, `right`, `left`, `top`, `bottom`, or `custom`.
3. Run the script and review the printed translation offset and entity counts.
4. Open or inspect the merged DXF if visual placement matters.

## Resources

- `scripts/merge_dxf.py`: DXF importer, placement, and writer.
- `references/usage.md`: Layout modes, arguments, and examples.
