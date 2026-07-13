# Primitive Recipes

Use these recipes to turn generic Layer 1-3 plans into existing primitive and modifier scripts. Choose the simplest recipe that preserves contact, alignment, and mechanical intent.

## Common Module Recipes

### Base, plate, or block

- Use `scripts/skill_build_box.py` for simple rectangular bases, blocks, beams, clamp jaws, and covers.
- Use `scripts/skill_build_mold_plate.py` or `scripts/skill_build_hole_pattern_plate.py` for plates with regular mounting holes.
- Add `scripts/skill_make_chamfer.py` or `scripts/skill_make_fillet.py` after the body exists.

### Columns, pins, rods, and shafts

- Use `scripts/skill_build_cylinder.py` for vertical posts, punches, pins, pistons, shafts, bosses, and plugs.
- Use `scripts/skill_build_oriented_cylinder.py` for horizontal shafts, rollers, handles, and cross pins.
- Place the cylinder bottom on the parent top face unless it is a shaft supported by bearing blocks.

### Beams, rails, brackets, and arms

- Use `scripts/skill_build_box.py` for axis-aligned beams and rails.
- Use `scripts/skill_build_oriented_box.py` for diagonal braces, angled clamp arms, and non-axis-aligned supports.
- Attach beam ends to columns, side plates, or brackets.

### Hoppers, funnels, cones, and tapered features

- Use `scripts/skill_build_truncated_cone.py` for hoppers, funnels, tapered punches, cones, and nozzle transitions.
- Align the outlet centerline to the receiving die, port, chute, or work zone.

### Wheels, washers, collars, and handwheels

- Use `scripts/skill_build_washer.py` for rings, flanges, collars, and simplified handwheels.
- Use `scripts/skill_build_cylinder.py` plus `scripts/skill_build_ring_cutter.py` and `scripts/skill_boolean_cut.py` when a custom disk needs a through hole.
- Use `scripts/skill_build_true_gear.py` for visible gears.

### Springs, fasteners, and joint cues

- Use `scripts/skill_build_spring.py` for return springs, compression springs, or visual compliance cues.
- Use `scripts/skill_build_hex_nut.py` and `scripts/skill_build_washer.py` around visible threaded joints.
- Fasteners should sit on real joint faces, not float beside the assembly.

### Holes, slots, grooves, and machining details

- Use `scripts/skill_build_drilled_plate.py` or `scripts/skill_build_hole_pattern_plate.py` for regular drilled plates.
- Use `scripts/skill_build_ring_cutter.py`, `scripts/skill_build_spline_cutter.py`, `scripts/skill_build_radial_grooves.py`, and `scripts/skill_boolean_cut.py` for custom cuts.
- Use `scripts/skill_make_chamfer.py` and `scripts/skill_make_fillet.py` after cuts when edges need cleanup.

### Freeform covers and shells

- Use `references/freeform-surface-skills.md` plus semantic surface scripts for curved covers, ergonomic shells, and lofted panels.
- Add simple box/cylinder bosses or flanges for mounting points.

## Generic Tablet Press Recipe

Treat a tablet press as a press or stamping mechanism archetype, not a Layer 4 specialized family.

Suggested modules:

- `base_plate`: box or hole-pattern plate, bottom at `z = 0`.
- `left_column` and `right_column`: vertical cylinders mounted on the base top face.
- `top_crosshead`: box beam attached to both columns near their top ends.
- `ram_or_punch`: vertical cylinder aligned to the die centerline and guided by the crosshead.
- `lower_die`: short cylinder or box mounted on the base top face under the punch.
- `hopper`: truncated cone mounted to the frame with outlet aligned to the lower die or feed zone.
- `feed_disk_or_handwheel`: washer or cylinder attached to a shaft/bracket, not floating beside the machine.
- `fasteners`: nuts/washers on base-column and crosshead-column joints.

Coordinate strategy:

- Put the base bottom at `z = 0`.
- Put columns with bottom `z = base_height`.
- Put the crosshead so its ends overlap or touch the column centerlines.
- Put the die center at the work-zone origin.
- Align punch, die, and hopper outlet on the same centerline unless the request states an offset feed.
- Attach any wheel, handle, or feed disk to a visible shaft, bracket, or frame face.

Acceptance checks:

- No top plate, wheel, fastener, or hopper should float away from the frame.
- The press load path should read as base -> columns/frame -> crosshead -> punch -> die -> base.
- The feed path should read as hopper/chute -> die or feed disk.
