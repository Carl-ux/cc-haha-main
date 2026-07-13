---
name: image-to-cad-text
description: "Convert a part or assembly image into structured Phyclaw CAD request text. Use when an agent needs to inspect a PNG/JPG and produce visual JSON plus next-step Chinese CAD text for supported families such as bearings, press fixtures, sprocket shafts, layered mold fixtures, raised linear manifolds, cooling towers, J26003 mold blocks/cores, or a generic unsupported part description."
when_to_use: "Use when the user explicitly invokes this skill, or when /rebuild-cad receives image-based reconstruction input and needs normalized CAD text before planning."
---

# Image to CAD Text

## Runtime Requirements

Use Python 3 from this skill base directory.

For real image analysis, provide an OpenAI-compatible vision model:

- `VISION_VLM_API_KEY`
- `VISION_VLM_MODEL`
- optional `VISION_VLM_BASE_URL`, defaulting to `https://api.openai.com/v1`

No FreeCAD server is required unless `--run-downstream --freecad` is used.

## Quick Start

Convert an image to visual JSON and the next CAD request text:

```bash
python scripts/quick_image_to_cad_text.py \
  --image /path/to/part.png \
  --out /tmp/image_to_cad_text.json \
  --model "$VISION_VLM_MODEL"
```

Run offline with a bundled mock response:

```bash
python scripts/quick_image_to_cad_text.py \
  --image /path/to/part.png \
  --out /tmp/image_to_cad_text.json \
  --mock-response-json references/mock-mold-machine-output.json
```

If the Phyclaw project root is available, pass it for policy validation and optional downstream execution:

```bash
python scripts/quick_image_to_cad_text.py \
  --image /path/to/part.png \
  --out /tmp/image_to_cad_text.json \
  --project-root /path/to/phyclaw
```

## Workflow

1. Run `quick_image_to_cad_text.py` on the image.
2. Inspect `result.visual_spec` for observed geometry, visible counts, arrays, holes, ribs, plates, posts, and missing dimensions.
3. Use `next_step_input_text` as the next natural-language generation prompt.
4. If `matched_task_type` is `mold_machine`, continue with `$build-mold-machine`.
5. If `matched_task_type` is `linear_manifold`, continue with `$build-linear-manifold`.
6. If `matched_task_type` is `j26003`, continue with `$build-j26003`.
7. If `matched_task_type` is `unsupported`, treat `next_step_input_text` as a generic CAD description until a downstream policy or builder exists for that part family.

## Resources

- `scripts/quick_image_to_cad_text.py`: OpenAI-compatible VLM sidecar that emits visual JSON, parameter patches, canonical text, validation, and optional downstream execution.
- `references/usage.md`: Supported part-family guide, output schema, and command details.
- `references/vision-guided-param-form.md`: Original Phyclaw form describing visual extraction and parameter completion.
- `references/mock-generic-sheet-output.json`: Unsupported sheet/plate example.
- `references/mock-mold-machine-output.json`: Layered mold fixture example.
- `references/mock-j26003-output.json`: J26003 core/block example.
