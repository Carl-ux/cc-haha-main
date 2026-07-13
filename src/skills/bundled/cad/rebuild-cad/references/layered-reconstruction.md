# Layered CAD Reconstruction Reference

## L1-L3 Generic Fallback

When a request does not clearly match a Layer 4 specialized part family, use a Layer 1-3 generic mechanical reconstruction plan rather than placing unrelated solids. First classify the target as one of these generic mechanical archetypes:

- Single solid part.
- Plate or enclosure.
- Frame machine.
- Press or stamping mechanism.
- Rotating mechanism.
- Pipe or fluid body.
- Jig or fixture.
- Shell or freeform surface.

The initial plan must include the functional modules, assembly tree, coordinate table, contact/attachment graph, execution script sequence, and acceptance checks. Missing dimensions should appear as assumptions or missing dimensions, but they do not block the first complete plan.

## No Floating Parts

Default reconstruction is assembled, not exploded. Every object except the root base or ground reference must declare how it is mounted, supported, attached, aligned, or used as a cutter.

Examples:

- `left_column mounted_to base_plate top face`
- `crosshead attached_to left_column and right_column`
- `hopper outlet aligned_with lower_die centerline`
- `punch aligned_with lower_die centerline and guided_by crosshead`

Only separate parts when the user asks for an exploded view, comparison layout, or isolated inspection view.

## Layer 1: Basic Geometry

Use primitives and direct body generators:

- Boxes, oriented boxes, cylinders, oriented cylinders, truncated cones, spheres.
- Mold plates, drilled plates, divided plates, and hole-pattern plates.
- Mechanical primitives such as gears, springs, washers, and hex nuts.
- Freeform surface scripts when the part has curved semantic bodies.

Default child skill: `/build-freecad-primitives`.

## Layer 2: Feature Machining

Use features that modify or cut existing geometry:

- Boolean cuts.
- Hole grids and drilled patterns.
- Ring cutters, spline cutters, grooves, and slots.
- Fillets and chamfers.

Default child skill: `/build-freecad-primitives`.

## Layer 3: Assembly

Use assembly logic when multiple generated bodies need stable relative placement:

- Stable names for generated bodies and cutters.
- Coordinate placement and repeated module offsets.
- Final part or subassembly positioning.
- Multi-body module scripts when they keep coordinates consistent.

Default child skills: `/build-freecad-primitives`, `/build-linear-manifold`, `/build-mold-machine`.

## Layer 4: Specialized Part Families

Prefer a specialized skill when the target matches a known part family:

- `/build-j26003`: rectangular J26003 mold block/core with front hole arrays, top plates, side holes, bottom rails/notches, or lower spline-rib core insert.
- `/build-mold-machine`: layered injection-mold fixture with yellow/orange top tooling plate, steel body, top hole grid, guide posts, front nozzles/connectors, side fasteners, and base pads.
- `/build-linear-manifold`: raised manifold/nozzle bar with long beam, stand plates, pin row, support rail, ports, face screws, and end blocks.

## Confirmation Gate

The planner must stop after presenting one complete Layer 1-4 plan and ask whether to execute. Running FreeCAD scripts, invoking execution-oriented child skills, or assuming approval is not allowed before confirmation.

Do not ask step-by-step, layer-by-layer, feature-by-feature, or script-by-script planning questions before the initial plan. Missing dimensions or uncertain details should be listed as assumptions or missing dimensions inside the complete plan, not used to block planning.
