# Build Linear Manifold Usage

## Purpose

Generate standalone FreeCAD assemblies for Phyclaw's linear manifold family: a long gray body, repeated nozzles or pins, front fastener rows, blue auxiliary ports, locators, and optional raised support structure.

## Preferred Raised Assembly

```bash
python scripts/skill_build_raised_linear_manifold_assembly.py \
  --L 240 --beam-D 34 --beam-H 24 --stand-H 30 \
  --station-count 8 --pin-R 3 --pin-L 36 \
  --support-drop 10 --fastener-rows 1 \
  --name-prefix RaisedManifoldA
```

Key arguments:

- `--L`: main beam length.
- `--beam-D`: beam depth along Y.
- `--beam-H`: beam height.
- `--stand-H`: height that raises the beam above ground.
- `--station-count`: number of repeated pin/nozzle stations.
- `--pin-R`, `--pin-L`: pin radius and length.
- `--support-drop`: vertical budget for the comb-like pin support rail.
- `--station-pitch`: explicit station pitch; `0` derives pitch from `L`.
- `--fastener-rows`: number of front face fastener rows.
- `--x`, `--y`, `--z`: assembly origin controls.
- `--name-prefix`: output object prefix.

## Compact Legacy Assembly

```bash
python scripts/skill_build_linear_manifold_assembly.py \
  --L 220 --W 34 --H 24 \
  --nozzle-count 8 --nozzle-R 3 --nozzle-L 28 \
  --fastener-cols 10 --fastener-rows 2 \
  --name-prefix ManifoldA
```

Use this when the user asks for a simpler block-style manifold with leaning top/back nozzles.

## Notes

- Both scripts remove previous objects with the same `name-prefix`.
- Coordinates are millimeters.
- The scripts are deterministic; if FreeCAD shows old geometry, rerun with a fresh prefix or clear the document.
