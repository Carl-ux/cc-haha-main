from __future__ import annotations

import argparse

from freecad_utils import py_string, print_result, send_to_freecad


def build_script(
    L: float,
    W: float,
    top_H: float,
    core_H: float,
    base_H: float,
    x: float,
    y: float,
    z: float,
    base_pad_count: int,
    base_pad_gap: float,
    name_prefix: str,
) -> str:
    return f"""
import FreeCAD as App
import Part
import FreeCADGui as Gui

doc = App.activeDocument()
if not doc:
    doc = App.newDocument("Master_Agent_Workspace")

prefix = {py_string(name_prefix)}

for obj in list(doc.Objects):
    if obj.Name.startswith(prefix + "_") or obj.Label.startswith(prefix + "_"):
        doc.removeObject(obj.Name)

L = {L}
W = {W}
top_H = {top_H}
core_H = {core_H}
base_H = {base_H}
x = {x}
y = {y}
z = {z}
base_pad_count = {base_pad_count}
base_pad_gap = {base_pad_gap}

yellow = (1.0, 0.66, 0.0)
orange = (0.90, 0.42, 0.0)
steel = (0.62, 0.68, 0.70)
dark_steel = (0.32, 0.36, 0.38)

def add_box(name, length, width, height, cx, cy, bottom_z, color):
    shape = Part.makeBox(length, width, height)
    shape.translate(App.Vector(cx - length / 2.0, cy - width / 2.0, bottom_z))
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = shape
    obj.Label = name
    if obj.ViewObject:
        obj.ViewObject.ShapeColor = color
    return obj

base_z = z
core_z = base_z + base_H
top_z = core_z + core_H

add_box(prefix + "_Rear_Base_Rail", L, W * 0.20, base_H, x, y + W * 0.29, base_z, orange)

pad_width = W * 0.26
usable_L = L - base_pad_gap * (base_pad_count - 1)
pad_L = usable_L / base_pad_count
start_x = x - L / 2.0 + pad_L / 2.0
for i in range(base_pad_count):
    px = start_x + i * (pad_L + base_pad_gap)
    add_box(prefix + "_Front_Base_Pad_" + str(i + 1), pad_L, pad_width, base_H, px, y - W * 0.33, base_z, orange)

add_box(prefix + "_Core_Block", L * 0.94, W * 0.46, core_H, x, y - W * 0.05, core_z, steel)
add_box(prefix + "_Front_Manifold_Face", L * 0.90, W * 0.08, core_H * 0.72, x, y - W * 0.31, core_z + core_H * 0.14, dark_steel)
add_box(prefix + "_Top_Plate", L, W, top_H, x, y, top_z, yellow)

doc.recompute()
try:
    Gui.ActiveDocument.ActiveView.viewIsometric()
    Gui.ActiveDocument.ActiveView.fitAll()
except Exception:
    pass
print("Success")
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the layered yellow/steel mold-machine body shown in the reference family")
    parser.add_argument("--L", type=float, required=True, help="overall length")
    parser.add_argument("--W", type=float, required=True, help="overall width")
    parser.add_argument("--top-H", "--top_H", dest="top_H", type=float, required=True, help="top yellow plate thickness")
    parser.add_argument("--core-H", "--core_H", dest="core_H", type=float, required=True, help="middle steel core height")
    parser.add_argument("--base-H", "--base_H", dest="base_H", type=float, required=True, help="bottom pad height")
    parser.add_argument("--x", type=float, default=0.0)
    parser.add_argument("--y", type=float, default=0.0)
    parser.add_argument("--z", type=float, default=0.0)
    parser.add_argument("--base-pad-count", "--base_pad_count", dest="base_pad_count", type=int, default=3)
    parser.add_argument("--base-pad-gap", "--base_pad_gap", dest="base_pad_gap", type=float, default=4.0)
    parser.add_argument("--name-prefix", "--name_prefix", dest="name_prefix", type=str, default="MoldMachine")
    args = parser.parse_args()

    if min(args.L, args.W, args.top_H, args.core_H, args.base_H) <= 0:
        print("【执行失败】: L/W/top-H/core-H/base-H must be > 0.")
        return
    if args.base_pad_count <= 0:
        print("【执行失败】: base-pad-count must be > 0.")
        return

    result = send_to_freecad(
        build_script(
            args.L,
            args.W,
            args.top_H,
            args.core_H,
            args.base_H,
            args.x,
            args.y,
            args.z,
            args.base_pad_count,
            args.base_pad_gap,
            args.name_prefix,
        )
    )
    print_result(result, f"【生成成功】: 已创建模具机层叠主体 '{args.name_prefix}'。")


if __name__ == "__main__":
    main()
