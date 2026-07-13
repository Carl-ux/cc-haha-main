from __future__ import annotations

import argparse

from freecad_skill_utils import bool_text, py_string, send_to_freecad, success_or_failure


def build_script(
    L: float,
    W: float,
    H: float,
    rows: int,
    cols: int,
    hole_R: float,
    pitch_x: float,
    pitch_y: float,
    x: float,
    y: float,
    z: float,
    corner_R: float,
    include_corner_holes: bool,
    corner_hole_R: float,
    corner_margin: float,
    color: str,
    name: str,
) -> str:
    return f"""
import FreeCAD as App
import Part
import FreeCADGui as Gui

doc = App.activeDocument()
if not doc:
    doc = App.newDocument("Master_Agent_Workspace")

name = {py_string(name)}
old_obj = doc.getObject(name)
if old_obj:
    doc.removeObject(name)

L = {L}
W = {W}
H = {H}
rows = {rows}
cols = {cols}
hole_R = {hole_R}
pitch_x = {pitch_x}
pitch_y = {pitch_y}
x = {x}
y = {y}
z = {z}
corner_R = {corner_R}
include_corner_holes = {bool_text(include_corner_holes)}
corner_hole_R = {corner_hole_R}
corner_margin = {corner_margin}

shape = Part.makeBox(L, W, H)
shape.translate(App.Vector(x - L / 2.0, y - W / 2.0, z))

cyl_h = H + 2.0
start_x = x - (cols - 1) * pitch_x / 2.0
start_y = y - (rows - 1) * pitch_y / 2.0
for row in range(rows):
    for col in range(cols):
        cx = start_x + col * pitch_x
        cy = start_y + row * pitch_y
        hole = Part.makeCylinder(hole_R, cyl_h)
        hole.translate(App.Vector(cx, cy, z - 1.0))
        shape = shape.cut(hole)

if include_corner_holes:
    for cx, cy in [
        (x + L / 2.0 - corner_margin, y + W / 2.0 - corner_margin),
        (x - L / 2.0 + corner_margin, y + W / 2.0 - corner_margin),
        (x + L / 2.0 - corner_margin, y - W / 2.0 + corner_margin),
        (x - L / 2.0 + corner_margin, y - W / 2.0 + corner_margin),
    ]:
        hole = Part.makeCylinder(corner_hole_R, cyl_h)
        hole.translate(App.Vector(cx, cy, z - 1.0))
        shape = shape.cut(hole)

if corner_R > 0:
    try:
        shape = shape.makeFillet(corner_R, shape.Edges)
    except Exception:
        pass

obj = doc.addObject("Part::Feature", name)
obj.Shape = shape
obj.Label = name
color_map = {{
    "steel": (0.62, 0.68, 0.70),
    "yellow": (1.0, 0.66, 0.0),
    "orange": (0.95, 0.45, 0.0),
}}
if obj.ViewObject:
    obj.ViewObject.ShapeColor = color_map.get({py_string(color)}, (0.72, 0.72, 0.72))

doc.recompute()
try:
    Gui.ActiveDocument.ActiveView.viewIsometric()
    Gui.ActiveDocument.ActiveView.fitAll()
except Exception:
    pass
print("Success")
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a mold plate with a rectangular through-hole pattern")
    parser.add_argument("--L", type=float, required=True)
    parser.add_argument("--W", type=float, required=True)
    parser.add_argument("--H", type=float, required=True)
    parser.add_argument("--rows", type=int, required=True)
    parser.add_argument("--cols", type=int, required=True)
    parser.add_argument("--hole-R", dest="hole_R", type=float, required=True)
    parser.add_argument("--pitch-x", type=float, required=True)
    parser.add_argument("--pitch-y", type=float, required=True)
    parser.add_argument("--x", type=float, default=0.0)
    parser.add_argument("--y", type=float, default=0.0)
    parser.add_argument("--z", type=float, default=0.0)
    parser.add_argument("--corner-R", dest="corner_R", type=float, default=0.0)
    parser.add_argument("--include-corner-holes", action="store_true")
    parser.add_argument("--corner-hole-R", dest="corner_hole_R", type=float, default=5.0)
    parser.add_argument("--corner-margin", type=float, default=18.0)
    parser.add_argument("--color", type=str, default="yellow")
    parser.add_argument("--name", type=str, default="Hole_Pattern_Plate")
    args = parser.parse_args()

    if min(args.L, args.W, args.H, args.hole_R, args.pitch_x, args.pitch_y) <= 0:
        print("【执行失败】: dimensions, hole_R, pitch_x, and pitch_y must be > 0.")
        return
    if args.rows <= 0 or args.cols <= 0:
        print("【执行失败】: rows and cols must be > 0.")
        return
    if (args.cols - 1) * args.pitch_x + 2 * args.hole_R >= args.L:
        print("【执行失败】: hole pattern exceeds plate length.")
        return
    if (args.rows - 1) * args.pitch_y + 2 * args.hole_R >= args.W:
        print("【执行失败】: hole pattern exceeds plate width.")
        return

    result = send_to_freecad(
        build_script(
            args.L,
            args.W,
            args.H,
            args.rows,
            args.cols,
            args.hole_R,
            args.pitch_x,
            args.pitch_y,
            args.x,
            args.y,
            args.z,
            args.corner_R,
            args.include_corner_holes,
            args.corner_hole_R,
            args.corner_margin,
            args.color,
            args.name,
        )
    )
    success_or_failure(result, f"【生成成功】: 已创建孔阵列板 '{args.name}'。")


if __name__ == "__main__":
    main()
