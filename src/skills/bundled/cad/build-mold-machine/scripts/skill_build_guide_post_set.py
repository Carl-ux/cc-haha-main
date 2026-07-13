from __future__ import annotations

import argparse

from freecad_utils import py_string, print_result, send_to_freecad


def build_script(
    count: int,
    L: float,
    W: float,
    margin_x: float,
    margin_y: float,
    post_R: float,
    post_H: float,
    base_R: float,
    base_H: float,
    z: float,
    x: float,
    y: float,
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
    if obj.Name.startswith(prefix + "_GuidePost_") or obj.Label.startswith(prefix + "_GuidePost_"):
        doc.removeObject(obj.Name)

count = {count}
L = {L}
W = {W}
margin_x = {margin_x}
margin_y = {margin_y}
post_R = {post_R}
post_H = {post_H}
base_R = {base_R}
base_H = {base_H}
z = {z}
x = {x}
y = {y}

if count == 2:
    points = [
        (x - L / 2.0 + margin_x, y + W / 2.0 - margin_y),
        (x + L / 2.0 - margin_x, y + W / 2.0 - margin_y),
    ]
else:
    points = [
        (x - L / 2.0 + margin_x, y + W / 2.0 - margin_y),
        (x + L / 2.0 - margin_x, y + W / 2.0 - margin_y),
        (x - L / 2.0 + margin_x, y - W / 2.0 + margin_y),
        (x + L / 2.0 - margin_x, y - W / 2.0 + margin_y),
    ]

steel = (0.55, 0.58, 0.58)
dark = (0.18, 0.18, 0.18)

for idx, (px, py) in enumerate(points, start=1):
    base = Part.makeCylinder(base_R, base_H)
    base.translate(App.Vector(px, py, z))
    post = Part.makeCylinder(post_R, post_H)
    post.translate(App.Vector(px, py, z + base_H))
    groove1 = Part.makeCylinder(post_R * 1.04, post_H * 0.08)
    groove1.translate(App.Vector(px, py, z + base_H + post_H * 0.36))
    groove2 = Part.makeCylinder(post_R * 1.04, post_H * 0.08)
    groove2.translate(App.Vector(px, py, z + base_H + post_H * 0.66))

    base_obj = doc.addObject("Part::Feature", prefix + "_GuidePost_Base_" + str(idx))
    base_obj.Shape = base
    base_obj.Label = prefix + "_GuidePost_Base_" + str(idx)
    post_obj = doc.addObject("Part::Feature", prefix + "_GuidePost_" + str(idx))
    post_obj.Shape = post
    post_obj.Label = prefix + "_GuidePost_" + str(idx)
    g1_obj = doc.addObject("Part::Feature", prefix + "_GuidePost_DarkBand_A_" + str(idx))
    g1_obj.Shape = groove1
    g1_obj.Label = prefix + "_GuidePost_DarkBand_A_" + str(idx)
    g2_obj = doc.addObject("Part::Feature", prefix + "_GuidePost_DarkBand_B_" + str(idx))
    g2_obj.Shape = groove2
    g2_obj.Label = prefix + "_GuidePost_DarkBand_B_" + str(idx)

    for obj, color in [(base_obj, dark), (post_obj, steel), (g1_obj, dark), (g2_obj, dark)]:
        if obj.ViewObject:
            obj.ViewObject.ShapeColor = color

doc.recompute()
try:
    Gui.ActiveDocument.ActiveView.viewIsometric()
    Gui.ActiveDocument.ActiveView.fitAll()
except Exception:
    pass
print("Success")
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Build 2 or 4 guide posts for the mold-machine family")
    parser.add_argument("--count", type=int, choices=[2, 4], default=2)
    parser.add_argument("--L", type=float, required=True)
    parser.add_argument("--W", type=float, required=True)
    parser.add_argument("--margin-x", "--margin_x", dest="margin_x", type=float, default=24.0)
    parser.add_argument("--margin-y", "--margin_y", dest="margin_y", type=float, default=18.0)
    parser.add_argument("--post-R", "--post_R", dest="post_R", type=float, required=True)
    parser.add_argument("--post-H", "--post_H", dest="post_H", type=float, required=True)
    parser.add_argument("--base-R", "--base_R", dest="base_R", type=float, default=8.0)
    parser.add_argument("--base-H", "--base_H", dest="base_H", type=float, default=5.0)
    parser.add_argument("--z", type=float, required=True)
    parser.add_argument("--x", type=float, default=0.0)
    parser.add_argument("--y", type=float, default=0.0)
    parser.add_argument("--name-prefix", "--name_prefix", dest="name_prefix", type=str, default="MoldMachine")
    args = parser.parse_args()

    if min(args.L, args.W, args.margin_x, args.margin_y, args.post_R, args.post_H, args.base_R, args.base_H) <= 0:
        print("【执行失败】: dimensions and radii must be > 0.")
        return

    result = send_to_freecad(
        build_script(
            args.count,
            args.L,
            args.W,
            args.margin_x,
            args.margin_y,
            args.post_R,
            args.post_H,
            args.base_R,
            args.base_H,
            args.z,
            args.x,
            args.y,
            args.name_prefix,
        )
    )
    print_result(result, f"【生成成功】: 已创建 {args.count} 根导柱 '{args.name_prefix}_GuidePost_*'。")


if __name__ == "__main__":
    main()
