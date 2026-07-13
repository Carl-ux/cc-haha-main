---
name: build-freecad-primitives
description: "Create or modify FreeCAD geometry with Phyclaw primitive CAD generation scripts. Use when an agent needs deterministic boxes, cylinders, washers, mold plates, freeform surfaces, cutters, boolean cuts, fillets, chamfers, placement, or small assembly operations through the FreeCAD socket bridge."
when_to_use: "Use when the user explicitly invokes this skill, or after /rebuild-cad has selected Layer 1 basic geometry, Layer 2 feature machining, or Layer 3 simple assembly operations. For broad text/image reconstruction requests, invoke /rebuild-cad first."
---

# Build FreeCAD Primitives

## Runtime Requirements

Open FreeCAD first and run `references/freecad_socket_server.FCMacro` as a FreeCAD macro. The bundled scripts send commands to `127.0.0.1:10430`.

Use a Python 3 interpreter for the CLI wrappers. The generated FreeCAD code runs inside the macro server, so FreeCAD must have the `Part` workbench available.

## Quick Start

Create a centered box:

```bash
python scripts/skill_build_box.py --L 80 --W 40 --H 20 --x 0 --y 0 --z 0 --name BaseBlock
```

Cut one generated object from another:

```bash
python scripts/skill_boolean_cut.py --base BaseBlock --tool Cutter --name BaseBlock_Cut
```

## Workflow

1. Start the FreeCAD socket macro from `references/freecad_socket_server.FCMacro`.
2. For open-ended mechanical reconstruction, read `references/mechanical-archetypes.md`, `references/assembly-constraints.md`, and `references/primitive-recipes.md` before running scripts.
3. Do not read `scripts/*.py` by default. Use `references/primitive-command-reference.md` and `references/primitive-command-manifest.json` as the command contract.
4. Require an object naming table, coordinate table, and JSON command plan before execution. The table must name each object, script, dimensions, position, orientation, and parent/attachment reference.
5. Validate the JSON command plan with `python3 scripts/validate_primitive_plan.py --plan <plan.json>` before running any FreeCAD modeling script.
6. Choose the narrowest primitive or modifier script from the command reference and manifest.
7. Prefer contact-based coordinates: base top face, column centerlines, beam ends, mold/die center, hopper outlet to die center, shaft axes, and mating faces.
8. Use stable object names; later modifier scripts refer to existing FreeCAD object names or labels.
9. Build cutter/tool objects before boolean operations.
10. Run fillet/chamfer scripts only after the target object exists.
11. Execute only the normalized script sequence after validation succeeds.
12. Verify each command prints success and inspect the active FreeCAD document.
13. Report whether any floating parts, misaligned parts, or unconnected parts remain.

Read a `scripts/*.py` source file only when the manifest is missing a needed command, the validator reports a manifest defect, or a command fails and source-level debugging is necessary.

## Resources

- `references/usage.md`: Script catalog, common workflows, and example commands.
- `references/primitive-command-reference.md`: Fast agent-facing command contract. Read this instead of script source during normal execution.
- `references/primitive-command-manifest.json`: Machine-checkable script parameters, choices, object dependencies, and output names.
- `references/mechanical-archetypes.md`: Generic mechanical archetypes and required module patterns.
- `references/assembly-constraints.md`: Contact, alignment, coordinate, and no-floating rules for Layer 1-3 assemblies.
- `references/primitive-recipes.md`: Recipes that combine primitives into general mechanical structures.
- `references/freecad_socket_server.FCMacro`: FreeCAD macro socket bridge.
- `references/freeform-surface-skills.md`: Phyclaw notes for freeform surface scripts.
- `scripts/skill_build_box.py`, `scripts/skill_build_cylinder.py`: Basic solids.
- `scripts/skill_build_mold_plate.py`, `scripts/skill_build_hole_pattern_plate.py`: Mold-oriented plates.
- `scripts/skill_build_drilled_plate.py`, `scripts/skill_build_divided_plate.py`: Drilled and divided plate generators.
- `scripts/skill_build_true_gear.py`, `scripts/skill_build_spring.py`: Gear and spring generators.
- `scripts/skill_build_b_*.py`, `scripts/skill_build_radial_grooves.py`: Phyclaw B-series compartment and groove helpers.
- `scripts/skill_boolean_cut.py`, `scripts/skill_make_fillet.py`, `scripts/skill_make_chamfer.py`: Shape modification.
- `scripts/skill_build_semantic_*.py`, `scripts/skill_extrude_bspline.py`: Freeform surface generation.
- `scripts/validate_primitive_plan.py`: Validates command plans without connecting to FreeCAD or executing geometry scripts.
