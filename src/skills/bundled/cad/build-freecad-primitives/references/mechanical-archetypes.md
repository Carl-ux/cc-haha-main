# Generic Mechanical Archetypes

Use this reference before running primitive scripts for open-ended CAD reconstruction. Pick one archetype first, then create a functional module list and assembly tree.

## Archetype Catalog

### Single solid part

Use for one machined component such as a block, bracket, shaft collar, spacer, cap, adapter, or small housing.

Required modules:

- Primary body.
- Machined features: holes, slots, pockets, grooves, chamfers, fillets.
- Optional reference axes or datum-like cutters.

### Plate or enclosure

Use for flat plates, covers, boxes, trays, shells, and simple housings.

Required modules:

- Base plate or box body.
- Walls, lid, ribs, or panel divisions.
- Hole pattern, access openings, mounting bosses, edge treatment.

### Frame machine

Use for small equipment frames, stands, benchtop machines, gantries, and support structures.

Required modules:

- Grounded base or feet.
- Uprights or side plates.
- Crossmembers, rails, or top beam.
- Working module mounted to the frame.
- Fasteners, pads, or braces that show load paths.

### Press or stamping mechanism

Use for tablet press, arbor press, punching press, stamping fixture, and similar vertical-force machines. This is a generic Layer 1-3 archetype, not a Layer 4 special skill.

Required modules:

- Base plate with work zone.
- Columns or side frame mounted on the base.
- Top beam or crosshead attached to columns.
- Ram, punch, slider, or guided vertical actuator aligned to the work zone.
- Die, lower mold, or support block mounted on the base.
- Feed module such as hopper, chute, tray, or rotary table when requested.
- Handle, flywheel, cam, screw, spring, or drive cue when requested.
- Fasteners or collars at visible joints.

### Rotating mechanism

Use for wheels, pulleys, gears, shafts, bearing blocks, rollers, turntables, or simple transmissions.

Required modules:

- Main rotation axis.
- Shaft or hub.
- Wheel, gear, pulley, roller, or disk.
- Bearing/support blocks mounted to a base or frame.
- Coupled component or guard when requested.

### Pipe or fluid body

Use for manifolds, pipe blocks, nozzle bars, tanks, ducts, and simple valve bodies.

Required modules:

- Main body or tube.
- Ports and nozzles aligned to flow axes.
- Mounting pads or flanges.
- Internal bores represented by cutters or visible openings.
- Caps, plugs, or fasteners when visible.

### Jig or fixture

Use for clamps, locating fixtures, drilling guides, holders, and assembly aids.

Required modules:

- Base plate or frame.
- Locator pins, stops, V-blocks, or nests.
- Clamp arms, screws, springs, or handles.
- Workpiece envelope or datum cue when useful.
- Fastener holes and chamfer/fillet cleanup.

### Shell or freeform surface

Use for organic covers, ergonomic handles, aerodynamic panels, molded covers, and surface-driven parts.

Required modules:

- Reference footprint or support frame.
- Primary freeform surface.
- Boundary trims, ribs, mounting bosses, or flange plates.
- Contact surfaces that attach the shell to a base or mating part.

## Planning Requirements

For every archetype, produce these items before execution:

- Functional module list.
- Assembly tree from base/ground to details.
- Coordinate table with stable object names.
- Contact/attachment graph.
- Script sequence and dependency order.
- Acceptance checks for floating, misaligned, and unconnected parts.
