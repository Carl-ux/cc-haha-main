from __future__ import annotations

import argparse

from freecad_skill_utils import py_string, send_to_freecad, success_or_failure


def build_script(L: float, W: float, H: float, x: float, y: float, z: float, color: str, name: str) -> str:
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
x = {x}
y = {y}
z = {z}

shape = Part.makeBox(L, W, H)
shape.translate(App.Vector(x - L / 2.0, y - W / 2.0, z))
obj = doc.addObject("Part::Feature", name)
obj.Shape = shape
obj.Label = name

color_map = {{
    "steel": (0.62, 0.68, 0.70),
    "light_steel": (0.76, 0.84, 0.84),
    "dark_steel": (0.38, 0.42, 0.44),
    "yellow": (1.0, 0.66, 0.0),
    "orange": (0.95, 0.45, 0.0),
    "black": (0.05, 0.05, 0.05),
    "blue": (0.10, 0.45, 0.85),
    "red": (0.90, 0.06, 0.04),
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
    parser = argparse.ArgumentParser(description="Build a centered mold plate/block")
    parser.add_argument("--L", type=float, required=True)
    parser.add_argument("--W", type=float, required=True)
    parser.add_argument("--H", type=float, required=True)
    parser.add_argument("--x", type=float, default=0.0)
    parser.add_argument("--y", type=float, default=0.0)
    parser.add_argument("--z", type=float, default=0.0)
    parser.add_argument("--color", type=str, default="steel")
    parser.add_argument("--name", type=str, default="Mold_Plate")
    args = parser.parse_args()

    if args.L <= 0 or args.W <= 0 or args.H <= 0:
        print("【执行失败】: L/W/H must be > 0.")
        return

    result = send_to_freecad(build_script(args.L, args.W, args.H, args.x, args.y, args.z, args.color, args.name))
    success_or_failure(result, f"【生成成功】: 已创建模具板件 '{args.name}'。")


if __name__ == "__main__":
    main()
