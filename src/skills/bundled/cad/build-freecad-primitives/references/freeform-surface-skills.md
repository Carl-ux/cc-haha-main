# Freeform Surface Skills

These skills create freeform CAD geometry directly in FreeCAD through the local socket server. They do not require the policy model or planner.

## Semantic Height-Field Surface

Creates a rectangular B-spline surface from semantic modes such as dome, saddle, wave, fairing, bowl, and ramp_wave.

```bash
python skills/L1/skill_build_semantic_surface.py \
  --mode dome \
  --L 160 \
  --W 100 \
  --height 28 \
  --samples-u 17 \
  --samples-v 11 \
  --thickness 2 \
  --name Demo_Dome_Surface
```

```bash
python skills/L1/skill_build_semantic_surface.py \
  --mode saddle \
  --L 180 \
  --W 110 \
  --height 36 \
  --tilt-x 8 \
  --thickness 1.5 \
  --name Demo_Saddle_Surface
```

## Semantic Loft Surface

Creates a loft through semantic cross sections. Use `--solid` for a closed loft solid.

```bash
python skills/L1/skill_build_semantic_loft_surface.py \
  --mode wing \
  --path arc \
  --L 220 \
  --W 64 \
  --H 28 \
  --sections 9 \
  --camber 24 \
  --twist-deg 18 \
  --solid \
  --name Demo_Wing_Loft
```

## Semantic Ribbon Surface

Creates a two-rail ruled ribbon with wave, arch, S-curve, or twist semantics.

```bash
python skills/L1/skill_build_semantic_ribbon_surface.py \
  --mode twisted_wave \
  --L 240 \
  --W 46 \
  --height 24 \
  --waves 2 \
  --twist-deg 35 \
  --thickness 1 \
  --name Demo_Twisted_Ribbon
```

## Explicit B-Spline Surface Grid

Low-level import path for parsed UG/NX or dataset control grids.

```bash
python skills/L1/skill_build_bspline_surface_grid.py \
  --points '[[[-60,-40,0],[0,-40,18],[60,-40,0]],[[-60,0,12],[0,0,30],[60,0,12]],[[-60,40,0],[0,40,18],[60,40,0]]]' \
  --thickness 1 \
  --name Demo_Grid_Surface
```
