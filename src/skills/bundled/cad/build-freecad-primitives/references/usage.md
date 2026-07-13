# Build FreeCAD Primitives Usage

## Purpose

Use this skill for Phyclaw's lower-level FreeCAD generation operations. These scripts create named objects in the active FreeCAD document through the socket macro, then later scripts can modify or place those named objects.

## FreeCAD Bridge

1. Open FreeCAD.
2. Run `references/freecad_socket_server.FCMacro` from FreeCAD's macro runner.
3. Leave FreeCAD open while running scripts.

The macro listens on `127.0.0.1:10430`.

## Common Solids

```bash
python scripts/skill_build_box.py --L 80 --W 40 --H 20 --x 0 --y 0 --z 0 --name BaseBlock
python scripts/skill_build_cylinder.py --r 8 --h 30 --x 0 --y 0 --z 0 --name Pin
python scripts/skill_build_oriented_box.py --L 60 --W 12 --H 10 --x 0 --y 0 --z 10 --rz 20 --name AngledBlock
python scripts/skill_build_oriented_cylinder.py --r 4 --h 80 --axis y --x 0 --y -20 --z 18 --name FrontPin
python scripts/skill_build_truncated_cone.py --r1 12 --r2 6 --h 24 --name Taper
```

## Mold Plates

```bash
python scripts/skill_build_mold_plate.py \
  --L 220 --W 96 --H 18 --color yellow --name TopPlate

python scripts/skill_build_hole_pattern_plate.py \
  --L 220 --W 96 --H 18 --rows 3 --cols 8 --hole-R 1.4 \
  --pitch-x 22 --pitch-y 12 --color yellow --name TopPlate_Holes
```

Additional plate helpers:

```bash
python scripts/skill_build_drilled_plate.py \
  --L 220 --W 120 --H 16 --R 5 --margin 18 --name DrilledPlate

python scripts/skill_build_divided_plate.py \
  --L 250 --W 200 --H 20 --rows 2 --cols 2 --wall 8 \
  --R_out 30 --R_in 12 --name GridPlate
```

## Mechanical Details

```bash
python scripts/skill_build_true_gear.py --m 2 --z 24 --thickness 8 --name Sprocket_Raw
python scripts/skill_build_spring.py --R 8 --r 1.2 --pitch 6 --turns 8 --name Spring
python scripts/skill_build_washer.py --r_outer 8 --r_inner 4 --h 2 --name Washer
python scripts/skill_build_hex_nut.py --R_out 7 --R_in 4 --H 5 --name LockNut
```

`skill_build_true_gear.py` is a constructive tooth approximation from the handoff package. Use it for visual generation and planning, not for tooth-contact analysis.

## B-Series Mold Helpers

```bash
python scripts/skill_build_b_compartment_cavity.py --name B4GCompartmentCavityTool
python scripts/skill_build_b_compartment_core.py --name B4G_Top_Core
python scripts/skill_build_b_exhaust_grooves.py --z 42 --name B4G_Exhaust_Grooves
python scripts/skill_build_radial_grooves.py --z 18 --name RadialGrooves
```

These scripts generate B-series compartment cavity/core and groove tools for mold-style workflows.

## Cutters and Modifiers

```bash
python scripts/skill_build_ring_cutter.py --r_outer 18 --r_inner 8 --h 30 --name RingCutter
python scripts/skill_build_spline_cutter.py --N 8 --D 36 --d 20 --h 40 --name SplineCutter
python scripts/skill_boolean_cut.py --base BaseBlock --tool SplineCutter --name BaseBlock_Splined
python scripts/skill_make_fillet.py --part BaseBlock_Splined --radius 2 --strategy top_and_bottom --name BaseBlock_Filleted
python scripts/skill_make_chamfer.py --part BaseBlock_Filleted --radius 1 --strategy top --name BaseBlock_Chamfered
```

## Freeform Surfaces

Read `references/freeform-surface-skills.md` before using these scripts.

```bash
python scripts/skill_build_semantic_surface.py \
  --L 120 --W 50 --height 12 --samples-u 13 --samples-v 9 \
  --profile dome --name DomeSurface

python scripts/skill_build_semantic_loft_surface.py \
  --L 160 --W 32 --H 18 --sections 7 --camber 8 --twist-deg 12 \
  --solid --name LoftBody

python scripts/skill_build_semantic_ribbon_surface.py \
  --L 140 --W 16 --height 8 --waves 2 --thickness 1.5 \
  --name RibbonSurface
```

## Assembly Utilities

```bash
python scripts/skill_assemble_part.py --name Pin --x 20 --y 0 --z 30 --rz 0
python scripts/skill_finalize_gear_pair.py --large Large_Gear_Final --pinion Pinion_Final --x 60 --y 0 --z 0 --rz 4.5
```

## Notes

- Most scripts remove or hide same-name outputs before writing a new object.
- Coordinates are millimeters.
- Naming matters: boolean, fillet, chamfer, and assembly scripts refer to FreeCAD object names or labels.
- If a script reports that it cannot connect to FreeCAD, start or rerun the socket macro.
