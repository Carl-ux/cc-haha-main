# Image to CAD Text Usage

## Purpose

Convert a PNG/JPG of an industrial part or assembly into:

- `visual_spec`: visible structure such as plates, shafts, holes, arrays, ribs, posts, nozzles, screws, flanges, and missing dimensions.
- `matched_task_type`: one of the currently known Phyclaw generation families.
- `param_patch`: high-level parameters inferred from the image or filled with template defaults.
- `next_step_input_text`: dense Chinese CAD request text for the next generation skill.
- `validation`: parser/policy feedback when a Phyclaw project root is available.

## Supported Image Families

- `bearing`: deep-groove style bearing with inner ring, outer ring, ball row, and race grooves.
- `press_machine`: three-plate press/fixture assembly with vertical guide pillars, springs, anvil or tooling block, and visible fasteners.
- `sprocket_shaft`: sprocket mounted on a stepped shaft, often with spline teeth, shoulders, washers, nut, or side shaft segments.
- `mold_machine`: layered injection-mold style fixture or mold-machine assembly with an orange/yellow top tooling plate, steel/gray core block, rectangular top hole grid, guide posts, front protruding nozzles/connectors, side screw/washer rows, and base pads.
- `linear_manifold`: raised linear manifold or nozzle bar with a long beam, stand plates, pin row, comb-like rail support, front ports, and face screws.
- `cooling_tower`: tower/frame assembly with fans, louver/panel rows, coils, spray branches, and vertical frame members.
- `j26003`: rectangular industrial mold block/core family with a tall orange/yellow main block, front small-hole arrays, row of larger counterbored holes, side holes, top plates with screw grids, bottom rails/notches/panels, and optional lower cylindrical core insert with spline ribs.
- `unsupported`: any other part; the script still emits generic CAD text using visible plate, flange, hole, slot, bend, and ratio information.

## Basic Command

```bash
python scripts/quick_image_to_cad_text.py \
  --image /path/to/part.png \
  --out /tmp/image_to_cad_text.json \
  --api-key "$VISION_VLM_API_KEY" \
  --base-url "${VISION_VLM_BASE_URL:-https://api.openai.com/v1}" \
  --model "$VISION_VLM_MODEL"
```

Useful options:

- `--project-root /path/to/phyclaw`: root containing `infer_cad_tool_policy.py`; enables parser validation and downstream dry-run/freecad execution.
- `--run-downstream`: after validation, run the downstream planner in dry-run mode.
- `--freecad`: run downstream with real FreeCAD execution. Start the FreeCAD socket macro first.
- `--mock-response-json <json-or-path>`: offline test hook using a bundled mock response or raw JSON string.
- `--skip-generic-text-agent`: for unsupported images, skip the second VLM pass and use the deterministic generic fallback only.

## Reading Results

The most important fields are:

- `next_step_input_text`: copy this directly into the matching build skill or agent.
- `result.visual_spec`: observed geometry and counts from the image.
- `result.completed_param_patch`: template defaults plus image-derived high-level parameters.
- `result.missing_info`: dimensions or details the image cannot prove.
- `validation.ok`: true only when the generated text is accepted by the Phyclaw policy parser.

When `--project-root` is omitted, supported task text is still generated, but validation can report `project_root_missing_policy` because the bundled script does not include the full Phyclaw planner.

## Offline Examples

```bash
python scripts/quick_image_to_cad_text.py \
  --image /path/to/part.png \
  --out /tmp/mold_machine_text.json \
  --mock-response-json references/mock-mold-machine-output.json
```

```bash
python scripts/quick_image_to_cad_text.py \
  --image /path/to/part.png \
  --out /tmp/j26003_text.json \
  --mock-response-json references/mock-j26003-output.json
```

```bash
python scripts/quick_image_to_cad_text.py \
  --image /path/to/part.png \
  --out /tmp/generic_sheet_text.json \
  --mock-response-json references/mock-generic-sheet-output.json
```
