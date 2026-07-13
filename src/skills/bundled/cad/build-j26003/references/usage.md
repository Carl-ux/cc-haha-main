# Build J26003 Usage

## Purpose

Generate or reconstruct Phyclaw's J26003 mold block/core family in FreeCAD. The visible target geometry is a rectangular industrial mold body: tall orange/yellow main block, front small-hole arrays, a row of larger counterbored holes, side holes, top plates with screw grids, bottom panels/rails/notches, and optional lower cylindrical core insert with spline ribs.

The bundled scripts support three paths:

- Approximate parametric rebuild without NX payloads.
- STEP/STP reference import.
- NX-derived operation replay and materialization.

## Part Identification

Use this skill when the prompt, image, STEP, or NX payload is specifically about the J26003 mold block/core family:

- Front face contains arrays of small circular holes and larger counterbored holes.
- Top face has one or more attached rectangular plates with screw grids.
- Side faces have paired or repeated holes.
- Bottom region has rails, panels, cross slots, or notches.
- Core-only views show a lower cylindrical/stepped insert with repeated spline ribs.

For unrelated mold plates or generic prismatic blocks, use `$build-freecad-primitives` or a more specific downstream builder instead.

## Approximate Builder

```bash
python scripts/skill_build_j26003_approximation.py \
  --doc-name J26003_Approximate_Rebuild \
  --name-prefix J26003Approx \
  --clear-document true
```

Useful output arguments:

- `--screenshot-path /absolute/path/out.png`
- `--fcstd-path /absolute/path/out.FCStd`

The script exposes many model parameters using hyphen or underscore names. Use `--extra-params-json` for grouped overrides:

```bash
python scripts/skill_build_j26003_approximation.py \
  --extra-params-json '{"front_small_hole_count": 7, "spline_rib_count": 8}'
```

Common parameters:

- `--block-length`, `--block-depth`, `--block-height`: main body size.
- `--front-small-hole-count`, `--front-small-hole-rows`, `--front-small-hole-radius`: front small hole pattern.
- `--front-large-hole-count`, `--front-large-hole-radius`: larger front hole pattern.
- `--side-hole-count-per-side`, `--side-hole-radius`: side holes.
- `--top-plate-rows`, `--top-plate-cols`, `--top-plate-height`: top plate modules.
- `--core-enabled`, `--spline-rib-count`: lower core/rib content.

## STEP Reference Import

```bash
python scripts/skill_freecad_import_step_reference.py \
  --step_path /path/to/reference.step \
  --name J26003_STEP_Reference \
  --visibility false
```

Use this when the user provides a STEP/STP model to compare against or to keep as a transparent reference while rebuilding.

## NX Replay

```bash
python scripts/skill_freecad_replay_operation.py \
  --feature_id feature_001 \
  --source_operation extrude \
  --name MainExtrude \
  --parameters_json '[]' \
  --refs_json '{}' \
  --parents_json '[]' \
  --conversion_status replay_only
```

Read `references/J26003_PARAMETERIZED_SKILL_WORKFLOW.md` and `references/NX_PRT_CURVE_EXPORT_FOR_SKILL_REBUILD.md` before using replay. Replay is intended for NX-derived payloads, not general modeling prompts.

## Notes

- Coordinates are millimeters.
- `--clear-document true` clears the target FreeCAD document before building the approximate model.
- If a script cannot connect, start or rerun the FreeCAD socket macro.
