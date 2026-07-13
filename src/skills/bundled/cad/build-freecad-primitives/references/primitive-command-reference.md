# Primitive Command Reference

Use this file and `primitive-command-manifest.json` as the normal command contract. Do not read `scripts/*.py` by default. Read script source only when the manifest is missing a command, the validator reports a manifest bug, or a command fails and source-level debugging is required.

## Plan Shape

Before executing FreeCAD scripts, create and validate a JSON command plan:

```json
{
  "existing_objects": [],
  "commands": [
    {
      "script": "scripts/skill_build_box.py",
      "args": {
        "L": 80,
        "W": 40,
        "H": 20,
        "x": 0,
        "y": 0,
        "z": 0,
        "name": "base_plate"
      }
    }
  ]
}
```

Run the validator before executing:

```bash
python3 scripts/validate_primitive_plan.py --plan plan.json
```

The validator checks script names, required arguments, unknown arguments, value types, choices, and object dependencies. It prints normalized shell commands and does not connect to FreeCAD.

## Common L1 Commands

| Script | Required args | Common optional args | Output |
| --- | --- | --- | --- |
| `scripts/skill_build_box.py` | `L`, `W`, `H` | `x`, `y`, `z`, `name` | `name` |
| `scripts/skill_build_cylinder.py` | `r`, `h` | `x`, `y`, `z`, `name` | `name` |
| `scripts/skill_build_oriented_box.py` | `L`, `W`, `H`, `name` | `x`, `y`, `z`, `rz`, `color` | `name` |
| `scripts/skill_build_oriented_cylinder.py` | `r`, `h`, `name` | `x`, `y`, `z`, `axis`, `color` | `name` |
| `scripts/skill_build_truncated_cone.py` | `r1`, `r2`, `h` | `x`, `y`, `z`, `name` | `name` |
| `scripts/skill_build_washer.py` | `r_outer`, `r_inner`, `h` | `x`, `y`, `z`, `name` | `name` |
| `scripts/skill_build_hex_nut.py` | `R_out`, `R_in`, `H` | `x`, `y`, `z`, `name` | `name` |
| `scripts/skill_build_true_gear.py` | `m`, `z`, `thickness`, `name` | none | `name` |
| `scripts/skill_build_spring.py` | `R`, `r`, `pitch`, `turns` | `name` | `name` |

Coordinate defaults:

- Box and mold plate: `x/y` are center coordinates; `z` is bottom face.
- Vertical cylinder, washer, ring cutter, cone: `x/y` are bottom center; `z` is bottom face.
- Oriented cylinder: `x/y/z` are start center; `axis` is one of `x`, `y`, `z`, `-x`, `-y`, `-z`.

## Common L2 Commands

| Script | Required args | Dependencies | Output |
| --- | --- | --- | --- |
| `scripts/skill_build_ring_cutter.py` | `r_outer`, `r_inner`, `h` | none | `name` |
| `scripts/skill_build_spline_cutter.py` | `N`, `D`, `d`, `h` | none | `name` |
| `scripts/skill_boolean_cut.py` | `base`, `tool` | `base`, `tool` must exist | `name` |
| `scripts/skill_make_fillet.py` | `part`, `radius`, `name` | `part` must exist | `name` |
| `scripts/skill_make_chamfer.py` | `part`, `radius`, `name` | `part` must exist | `name` |

`strategy` for fillet/chamfer must be one of `all`, `top`, `bottom`, `top_and_bottom`, or `vertical`.

## Common L3 Commands

| Script | Required args | Dependencies | Output |
| --- | --- | --- | --- |
| `scripts/skill_assemble_part.py` | `name` | `name` must exist | same object |
| `scripts/skill_finalize_gear_pair.py` | none by default | `large` and `pinion` objects must exist | same objects |

Use `skill_assemble_part.py` for final placement only after the object exists. It does not create a new object.

## Example: Generic Tablet Press Skeleton

```json
{
  "commands": [
    { "script": "scripts/skill_build_box.py", "args": { "L": 220, "W": 160, "H": 18, "z": 0, "name": "base_plate" } },
    { "script": "scripts/skill_build_cylinder.py", "args": { "r": 8, "h": 150, "x": -70, "y": 0, "z": 18, "name": "left_column" } },
    { "script": "scripts/skill_build_cylinder.py", "args": { "r": 8, "h": 150, "x": 70, "y": 0, "z": 18, "name": "right_column" } },
    { "script": "scripts/skill_build_box.py", "args": { "L": 160, "W": 24, "H": 18, "x": 0, "y": 0, "z": 150, "name": "top_crosshead" } },
    { "script": "scripts/skill_build_cylinder.py", "args": { "r": 9, "h": 65, "x": 0, "y": 0, "z": 85, "name": "ram_punch" } },
    { "script": "scripts/skill_build_cylinder.py", "args": { "r": 18, "h": 10, "x": 0, "y": 0, "z": 18, "name": "lower_die" } },
    { "script": "scripts/skill_build_truncated_cone.py", "args": { "r1": 26, "r2": 8, "h": 48, "x": 0, "y": -38, "z": 98, "name": "hopper" } }
  ]
}
```

After validation, execute the normalized commands in order from the skill root while FreeCAD and the socket macro are running.
