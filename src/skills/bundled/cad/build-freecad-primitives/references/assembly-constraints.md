# Assembly Constraints for Layer 1-3 Reconstruction

Use this reference to keep primitive-based CAD reconstruction physically coherent.

## No Floating Parts

Default output is an assembled model. Every object except the root base or explicit ground reference must have one relationship:

- `mounted_to`: bottom or mating face touches a parent face.
- `supports`: object carries another object through contact.
- `attached_to`: object is fixed to one or more parents.
- `aligned_with`: centerline, axis, or symmetry plane matches another object.
- `cuts`: cutter object modifies a named parent.

Only place objects apart from the assembly when the user explicitly asks for an exploded view, comparison layout, or isolated inspection view.

## Coordinate Convention

Use a simple world frame unless a specialized script documents another convention:

- `x`: left/right across the model.
- `y`: front/back depth.
- `z`: vertical height.
- Base plates should normally sit with their bottom at `z = 0`.
- Boxes are easiest to reason about as center `x/y` with a known bottom/top height.
- Vertical cylinders use center `x/y`, bottom `z`, radius, and height.
- Oriented cylinders and oriented boxes must state their axis endpoints or orientation.

## Coordinate Table

Create a coordinate table before running scripts:

| object | role | script | dimensions | position/orientation | parent reference | attachment |
| --- | --- | --- | --- | --- | --- | --- |
| base_plate | root support | `skill_build_box.py` | L/W/H | bottom at z=0 | ground | root |
| left_column | frame support | `skill_build_cylinder.py` | r/h | bottom on base top | base_plate | mounted_to |

The table can be concise, but every final object and every cutter must be named.

## Contact Rules

- Put columns, posts, bearing blocks, dies, and housings on a base or parent top face.
- Attach beams and crossheads to columns, side plates, or brackets; do not leave them hanging near supports.
- Align punches, dies, hoppers, nozzles, shafts, and bearings by centerline or axis.
- For hole or slot cutters, position the cutter so it fully passes through the target.
- For arrays, define the first center, spacing, count, and the parent face or axis.
- For fasteners, washers, and nuts, put them on visible joint faces or around named holes.
- For springs, show the two supported endpoints or the guide axis.

## Assembly Tree

Represent the build order from coarse structure to detail:

1. Root support: base, ground plate, frame foot, or enclosure body.
2. Primary load path: columns, side plates, rails, or shaft supports.
3. Working module: die, punch, rotor, clamp, pipe body, or shell surface.
4. Secondary modules: hopper, handle, motor cue, chute, cover, guard, or adapter.
5. Details: holes, grooves, fasteners, washers, fillets, and chamfers.

## Acceptance Checks

After execution, report:

- Floating parts: objects without contact, attachment, or explicit exploded-view intent.
- Misaligned parts: important axes or centerlines that should coincide but do not.
- Unconnected parts: modules with no declared parent in the assembly tree.
- Cutter leftovers: temporary cutters that should be hidden, removed, or named as construction aids.
- Scale plausibility: proportions that look impossible for the requested machine or part.
