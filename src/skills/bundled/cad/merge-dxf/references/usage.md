# Merge DXF Usage

## Purpose

Import modelspace content from a second DXF into a first DXF and save the combined result. The first DXF is used as the base document.

## Command

```bash
python scripts/merge_dxf.py \
  --first /path/to/base.dxf \
  --second /path/to/imported.dxf \
  --output /path/to/merged.dxf \
  --layout right \
  --gap 20
```

## Arguments

- `--first`: Base DXF. This document receives imported content.
- `--second`: DXF to import into the first.
- `--output`: Merged DXF path.
- `--layout`: `overlay`, `right`, `left`, `top`, `bottom`, or `custom`.
- `--gap`: Gap used by automatic right/left/top/bottom placement.
- `--dx`: X translation for `custom` layout.
- `--dy`: Y translation for `custom` layout.

## Layout Modes

- `overlay`: Preserve the second DXF's original coordinates.
- `right`: Place the second drawing to the right of the first.
- `left`: Place the second drawing to the left of the first.
- `top`: Place the second drawing above the first.
- `bottom`: Place the second drawing below the first.
- `custom`: Use `--dx` and `--dy`.

## Notes

- The script uses `ezdxf` and `ezdxf.addons.Importer`.
- Automatic placement depends on calculated drawing extents. If extents are unexpected, use `custom`.
