---
name: build-j26003
description: "Generate or rebuild the Phyclaw J26003 rectangular mold block/core in FreeCAD. Use when the target part has a tall orange/yellow mold block, front small-hole arrays, larger counterbored front holes, side holes, top plates with screw grids, bottom panels/rails/notches, or a lower cylindrical spline-rib core insert."
when_to_use: "Use when the user explicitly invokes this skill, or after /rebuild-cad or /image-to-cad-text identifies the J26003 rectangular mold block/core family. For broad text/image reconstruction requests, invoke /rebuild-cad first."
---

# Build J26003

## Part Family

J26003 refers to the Phyclaw mold block/core reconstruction family: a rectangular industrial mold body with front hole patterns, top attached plates, side holes, bottom rails or panels, and optional lower core-only geometry with spline ribs. Use this skill for that specific block/core family or for STEP/NX references of the same part, not as a generic mold generator.

## Runtime Requirements

Open FreeCAD and run `references/freecad_socket_server.FCMacro` as a macro. The scripts connect to `127.0.0.1:10430`.

Use Python 3 from the skill base directory. STEP import and replay require FreeCAD's `Part` workbench in the running FreeCAD process.

## Quick Start

Build the approximate visual/constructive J26003 model:

```bash
python scripts/skill_build_j26003_approximation.py \
  --doc-name J26003_Approximate_Rebuild \
  --name-prefix J26003Approx \
  --clear-document true
```

Optionally save outputs:

```bash
python scripts/skill_build_j26003_approximation.py \
  --screenshot-path /tmp/j26003.png \
  --fcstd-path /tmp/j26003.FCStd
```

## Workflow

1. Start the FreeCAD socket macro from `references/freecad_socket_server.FCMacro`.
2. Use `skill_build_j26003_approximation.py` for a complete-looking parametric model when no NX payload is available.
3. Use `skill_freecad_import_step_reference.py` to load a STEP/STP reference into the active FreeCAD document.
4. Use `skill_freecad_replay_operation.py` only when you have NX-derived operation payloads or exported curve references.
5. Read `references/J26003_PARAMETERIZED_SKILL_WORKFLOW.md` for the full parameterized workflow before replaying NX-derived rebuild steps.
6. Verify success in FreeCAD and check any requested screenshot or FCStd path.

## Resources

- `scripts/skill_build_j26003_approximation.py`: Parametric approximate full J26003 builder.
- `scripts/skill_freecad_import_step_reference.py`: STEP/STP reference importer.
- `scripts/skill_freecad_replay_operation.py`: NX operation replay/materialization helper.
- `references/usage.md`: Quick parameter guide and example commands.
- `references/J26003_PARAMETERIZED_SKILL_WORKFLOW.md`: Phyclaw workflow notes for parameterized rebuilds.
- `references/NX_PRT_CURVE_EXPORT_FOR_SKILL_REBUILD.md`: NX curve export notes for rebuild packages.
- `references/freecad_socket_server.FCMacro`: FreeCAD socket bridge.
