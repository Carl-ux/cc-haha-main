---
name: build-mold-machine
description: "Generate a layered injection-mold style fixture/mold-machine assembly in FreeCAD. Use when the target part has a yellow/orange top tooling plate, steel core block, rectangular top hole grid, guide posts, front protruding nozzles/connectors, side screw or washer rows, and base pads."
when_to_use: "Use when the user explicitly invokes this skill, or after /rebuild-cad or /image-to-cad-text identifies the layered mold-machine fixture family. For broad text/image reconstruction requests, invoke /rebuild-cad first."
---

# Build Mold Machine

## Part Family

Use this skill for the Phyclaw layered mold-machine part family: a stacked mold fixture with a colored top plate, gray steel core/body, base layer, top through-hole grid, two or four guide posts, front connector/nozzle row, side fastener rows, and bottom pads. It is meant for the mold fixture visible as a compact rectangular tooling assembly, not for arbitrary freeform molds.

## Runtime Requirements

Open FreeCAD and run `references/freecad_socket_server.FCMacro` as a macro. The scripts connect to `127.0.0.1:10430`.

Use Python 3 from this skill base directory so `scripts/freecad_utils.py` is importable.

## Quick Start

Build the coordinated assembly:

```bash
python scripts/skill_build_mold_machine_assembly.py \
  --L 320 --W 150 --top-H 28 --core-H 34 --base-H 16 \
  --top-rows 3 --top-cols 8 --top-hole-R 1.4 \
  --nozzle-count 8 --guide-post-count 2 \
  --side-fastener-cols 10 --side-fastener-rows 2 \
  --name-prefix MoldA
```

## Workflow

1. Start the FreeCAD socket macro from `references/freecad_socket_server.FCMacro`.
2. Prefer `skill_build_mold_machine_assembly.py` for complete instances because it keeps all module coordinates consistent.
3. Use lower-level module scripts only for targeted edits or partial assemblies.
4. Keep a stable `--name-prefix`; rerunning with the same prefix replaces the previous objects for that assembly family.
5. Inspect the active FreeCAD document after success.

## Resources

- `scripts/skill_build_mold_machine_assembly.py`: Preferred coordinated full assembly.
- `scripts/skill_build_mold_machine_stack.py`: Layered top/core/base body.
- `scripts/skill_cut_top_plate_hole_grid.py`: Hole-grid cut for an existing top plate.
- `scripts/skill_build_guide_post_set.py`: Two or four guide posts.
- `scripts/skill_build_front_nozzle_row.py`: Front/back protruding nozzle row.
- `scripts/skill_build_side_fastener_rows.py`: Dense screw/washer rows.
- `references/usage.md`: Parameter guide and module examples.
- `references/manifest.json`: Original Phyclaw manifest for this family.
- `references/freecad_socket_server.FCMacro`: FreeCAD socket bridge.
