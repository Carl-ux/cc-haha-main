# Annotate Tolerances Usage

## Purpose

Add general tolerance values to prepared CAD annotation JSON. The script updates display text such as `25±0.2` and records structured `general_tolerance` metadata. It does not parse source DXF geometry or write DXF files directly.

## Supported Tolerance Tables

- `linear`: Linear dimensions, distances, diameters, and arc lengths.
- `radius_chamfer`: External radii, fillets, and chamfer heights.
- `angular`: Angular dimensions; the lookup size is the relevant shorter-side or leg length in millimetres.
- `auto`: Infer a table from explicit tolerance fields, `dimension_mode`, return type, source entity IDs, or item type. Fall back to `linear` if no stronger signal exists.

Supported grades are `f`, `m`, `c`, and `v`, including common English and Chinese aliases accepted by the script.

## Apply Tolerances

```bash
python scripts/annotate_tolerances.py \
  --input /path/to/hole_or_target_annotations.json \
  --output /path/to/tolerance_annotations.json \
  --feature-scope holes \
  --tolerance-type auto \
  --grade m \
  --missing-policy warn \
  --apply-to all
```

The input may contain:

- `annotation_targets` from horizontal-line, vertical-line, arc, or line-pair annotation workflows.
- `annotations` from grouped hole annotation workflows, including nested location dimensions and diameter lists.
- Source entities or source entity IDs used to infer whether a dimension is linear, radial/chamfer, or angular.

## Important Arguments

- `--feature-scope` / `--features`: Select which existing annotation features receive tolerances. It does not define which base dimensions should be generated.
- `--tolerance-type`: `auto`, `linear`, `radius_chamfer`, or `angular`.
- `--grade`: General tolerance grade `f`, `m`, `c`, or `v`.
- `--target-ids`: Process only matching IDs in `annotation_targets`.
- `--apply-to`: `all`, `targets`, or `annotations`.
- `--size-field`: Read the lookup size from a specific field.
- `--size`: Override the lookup size for every processed item. Avoid this in mixed-size batch JSON.
- `--nominal-precision`: Precision used when the input lacks existing dimension text.
- `--missing-policy warn`: Add `general_tolerance_error` and continue.
- `--missing-policy skip`: Continue without adding an error field.
- `--missing-policy error`: Stop on the first item that cannot be looked up.

## Feature Scopes

- `holes`: Hole diameters and hole-location dimensions only.
- `hole_diameters`: Hole diameter values only.
- `hole_locations`: Hole reference/location dimensions only.
- `horizontal_lines`: Horizontal-line distance targets only.
- `vertical_lines`: Vertical-line distance targets only.
- `line_pairs`: Explicit or parallel line-pair distance targets only.
- `lines`: Expand to horizontal lines, vertical lines, and line pairs.
- `arcs`: Arc radius, diameter, length, and corner-to-top targets only.
- `angular`: Angular dimension targets only.
- `all`: Process every supported feature.

For a combined JSON containing holes, lines, and arcs, this command updates only holes and reports the other targets as feature-filtered:

```bash
python scripts/annotate_tolerances.py \
  --input /path/to/combined_annotations.json \
  --output /path/to/hole_tolerance_annotations.json \
  --feature-scope holes \
  --grade m
```

When the user asks only for hole tolerances from a source DXF, first generate the normal complete base dimensions. Apply `--feature-scope holes` only to the hole annotation JSON, then render that tolerance-enriched hole JSON together with unchanged horizontal, vertical, and arc annotation JSON.

Only omit the other base annotation skills when the user explicitly says the base dimensions themselves should contain holes only.

## Lookup Only

```bash
python scripts/annotate_tolerances.py \
  --lookup-only \
  --tolerance-type radius_chamfer \
  --size 8 \
  --grade c
```

`--lookup-only` requires `--size` and does not read `--input` or write `--output`.

## Output

Updated target or dimension items may include:

- `dimension_text_base`: Nominal text without a tolerance suffix.
- `dimension_text`: Nominal text plus the `±` tolerance.
- `annotation_instruction`: Rendering text synchronized with `dimension_text`.
- `tolerance_annotation_value`: Explicit tolerance-aware text override.
- `general_tolerance`: Table, type, grade, nominal size, matched range, deviation, inference source, and source entity IDs.

Grouped hole annotations may also include `diameter_texts`, `diameter_text`, and `diameter_tolerances`.

The document metadata includes selected scopes plus updated, feature-filtered, and skipped counts under `metadata.general_tolerance_annotation`.

## Rendering

Pass the tolerance-enriched JSON to a renderer that reads `dimension_text`, `tolerance_annotation_value`, and `general_tolerance`. Keep the original source DXF as the rendering base:

```bash
python ../json-annotations-to-dxf/scripts/json2dxf.py \
  --input /path/to/tolerance_annotations.json \
  --dxf-input /path/to/source.dxf \
  --output /path/to/tolerance_annotations.dxf
```

If multiple annotation JSON files are rendered together, apply tolerances to each relevant JSON before merging so every target retains its own tolerance metadata.
