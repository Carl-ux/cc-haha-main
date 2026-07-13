---
name: build-linear-manifold
description: "Generate Phyclaw linear manifold FreeCAD assemblies. Use when an agent needs a raised linear manifold, nozzle or pin row module, front fasteners, colored ports, end blocks, support stands, or a standalone manifold assembly built through the FreeCAD socket bridge."
when_to_use: "Use when the user explicitly invokes this skill, or after /rebuild-cad or /image-to-cad-text identifies a raised linear manifold/nozzle-bar part family. For broad text/image reconstruction requests, invoke /rebuild-cad first."
---

# Build Linear Manifold

## Runtime Requirements

Open FreeCAD and run `references/freecad_socket_server.FCMacro` as a macro. The scripts connect to `127.0.0.1:10430`.

Use Python 3 from this skill base directory so `scripts/freecad_utils.py` is importable.

## Quick Start

Build the preferred raised manifold:

```bash
python scripts/skill_build_raised_linear_manifold_assembly.py \
  --L 240 --beam-D 34 --beam-H 24 --stand-H 30 \
  --station-count 8 --pin-R 3 --pin-L 36 \
  --support-drop 10 --fastener-rows 1 \
  --name-prefix RaisedManifoldA
```

## Workflow

1. Start the FreeCAD socket macro from `references/freecad_socket_server.FCMacro`.
2. Prefer `skill_build_raised_linear_manifold_assembly.py` for reference-like raised modules.
3. Use `skill_build_linear_manifold_assembly.py` for the older compact body/nozzle version.
4. Choose a unique `--name-prefix`; rerunning with the same prefix replaces the previous objects for that assembly.
5. Inspect the FreeCAD document after the script prints success.

## Resources

- `scripts/skill_build_raised_linear_manifold_assembly.py`: Preferred raised manifold with stands, comb support rail, pins, face screws, ports, and locators.
- `scripts/skill_build_linear_manifold_assembly.py`: Older compact manifold module with body, end blocks, leaning nozzles, fasteners, ports, and locators.
- `scripts/freecad_utils.py`: Socket helper imported by the assembly scripts.
- `references/usage.md`: Parameter guidance and examples.
- `references/manifest.json`: Original Phyclaw manifest for this family.
- `references/freecad_socket_server.FCMacro`: FreeCAD socket bridge.
