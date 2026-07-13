# Build Mold Machine Usage

## Purpose

Generate the Phyclaw layered mold-machine family in FreeCAD: a compact rectangular injection-mold style fixture with a yellow/orange top tooling plate, gray steel core/body, base layer, rectangular top through-hole grid, two or four guide posts, front connector/nozzle row, side screw/washer rows, and base pads.

## Part Identification

Use this skill when the image or prompt describes the actual mold fixture geometry:

- Stacked rectangular plates or blocks, usually yellow/orange over gray/steel.
- A regular grid of holes on the top plate.
- Front-facing protruding nozzles, connectors, or cylindrical pins.
- Vertical guide posts near the ends or corners.
- Rows of small screws/washers on the side faces.
- Bottom support pads or base rails.

Do not use it for a generic mold cavity, a standalone mold plate, or a freeform plastic part unless those visible features match the layered fixture family.

## Coordinated Full Assembly

```bash
python scripts/skill_build_mold_machine_assembly.py \
  --L 320 --W 150 --top-H 28 --core-H 34 --base-H 16 \
  --top-rows 3 --top-cols 8 --top-hole-R 1.4 \
  --nozzle-count 8 --guide-post-count 2 \
  --side-fastener-cols 10 --side-fastener-rows 2 \
  --name-prefix MoldA
```

Key arguments:

- `--L`, `--W`: overall length and width.
- `--top-H`, `--core-H`, `--base-H`: top plate, middle core, and base heights.
- `--top-rows`, `--top-cols`, `--top-hole-R`: top hole grid.
- `--nozzle-count`: number of front nozzles.
- `--guide-post-count`: `2` or `4`.
- `--side-fastener-cols`, `--side-fastener-rows`: front fastener grid.
- `--x`, `--y`, `--z`: assembly origin controls.
- `--name-prefix`: output object prefix.

## Module Scripts

Build only the layered body:

```bash
python scripts/skill_build_mold_machine_stack.py \
  --L 320 --W 150 --top-H 28 --core-H 34 --base-H 16 \
  --base-pad-count 3 --name-prefix MoldA
```

Cut a top plate hole grid:

```bash
python scripts/skill_cut_top_plate_hole_grid.py \
  --target MoldA_Top_Plate --rows 3 --cols 8 --hole-R 1.4 \
  --pitch-x 22 --pitch-y 12 --z-min 48 --cut-H 36 \
  --name MoldA_Top_Plate_Holes
```

Add guide posts:

```bash
python scripts/skill_build_guide_post_set.py \
  --count 2 --L 320 --W 150 --post-R 6 --post-H 45 \
  --base-R 9 --base-H 5 --z 78 --name-prefix MoldA
```

Add a nozzle row:

```bash
python scripts/skill_build_front_nozzle_row.py \
  --count 8 --pitch 28 --nozzle-R 3 --nozzle-L 28 \
  --collar-R 4.5 --front-y -78 --z 30 --name-prefix MoldA
```

Add fastener rows:

```bash
python scripts/skill_build_side_fastener_rows.py \
  --rows 2 --cols 10 --pitch-x 24 --pitch-z 10 \
  --screw-R 1.5 --washer-R 3 --face-y -76 --center-z 34 \
  --name-prefix MoldA
```

## Notes

- Coordinates are millimeters.
- The full assembly derives internal interface coordinates from one size spec; use it before hand-placing modules.
- Module scripts are useful when updating an existing FreeCAD scene.
