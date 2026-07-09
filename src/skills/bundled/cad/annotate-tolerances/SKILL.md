---
name: annotate-tolerances
description: "Apply ISO-style general tolerances to selected CAD annotation feature types and preserve structured tolerance metadata for DXF rendering. Use when an agent needs customized ± tolerances for only holes, only hole diameters or locations, horizontal or vertical line distances, line pairs, arcs, angular dimensions, selected target IDs, or an f/m/c/v tolerance lookup by nominal size."
---

# Annotate Tolerances

## Quick Start

Apply medium-grade general tolerances and infer the tolerance table from each annotation:

```bash
python scripts/annotate_tolerances.py \
  --input /path/to/prepared_annotations.json \
  --output /path/to/tolerance_annotations.json \
  --feature-scope holes \
  --tolerance-type auto \
  --grade m
```

## Workflow

1. Start from annotation JSON produced by a hole, line, arc, or line-pair annotation skill.
2. Translate only the requested tolerance subset into `--feature-scope`. Do not interpret it as the base-dimension scope.
3. Use `--tolerance-type auto` unless the user explicitly specifies linear, external-radius/chamfer, or angular tolerances.
4. Choose the requested general tolerance grade: `f`, `m`, `c`, or `v`; default to `m` only when no grade is provided.
5. Use explicit input and output paths. Do not overwrite the source annotation JSON unless the user requests it.
6. Review updated, feature-filtered, and skipped counts.
7. Render the tolerance-enriched JSON together with unchanged base-annotation JSON for other feature types.

## Selection and Safety

- Use `--feature-scope holes` when the user requests only hole tolerances. It changes only hole dimensions; it does not remove or disable existing line and arc base dimensions.
- Distinguish “only hole tolerances” from “only hole dimensions.” The former keeps all normal base dimensions and applies tolerances only to holes.
- Use `--feature-scope hole_diameters` or `hole_locations` for a narrower hole-only result.
- Combine scopes when requested, for example `--feature-scope holes arcs`.
- Use `horizontal_lines`, `vertical_lines`, `line_pairs`, `arcs`, or `angular` for other feature-specific workflows.
- Use `--target-ids` to narrow selected `annotation_targets` after feature filtering.
- Use `--apply-to targets` for line/arc targets, `--apply-to annotations` for grouped hole annotations, or `all` for both.
- Use `--missing-policy warn` for normal batch work so unsupported items are recorded without stopping the run.
- Use `--missing-policy error` only when every requested dimension must receive a tolerance.
- Use `--size` only as an explicit global override; it replaces the nominal size used for every processed item.
- Use `--size-field` only when the input schema stores the nominal value in a known nonstandard field.

## Lookup Only

Query the bundled tolerance table without reading or writing JSON:

```bash
python scripts/annotate_tolerances.py \
  --lookup-only \
  --tolerance-type linear \
  --size 25 \
  --grade m
```

Read `references/usage.md` before combining feature scopes, choosing a forced tolerance type, applying a global size override, or diagnosing skipped dimensions.

## Resources

- `scripts/annotate_tolerances.py`: Applies or looks up general tolerance values.
- `references/usage.md`: Supported tables, input structures, parameters, output fields, and rendering guidance.
