from __future__ import annotations

import argparse

from freecad_utils import py_string, print_result, send_to_freecad


def build_script(
    count: int,
    pitch: float,
    nozzle_R: float,
    nozzle_L: float,
    collar_R: float,
    collar_L: float,
    center_x: float,
    front_y: float,
    z: float,
    direction: str,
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
    if obj.Name.startswith(prefix + "_FrontNozzle_") or obj.Label.startswith(prefix + "_FrontNozzle_"):
        doc.removeObject(obj.Name)

count = {count}
pitch = {pitch}
nozzle_R = {nozzle_R}
nozzle_L = {nozzle_L}
collar_R = {collar_R}
collar_L = {collar_L}
center_x = {center_x}
front_y = {front_y}
z = {z}
direction = {py_string(direction)}

sign = -1.0 if direction == "front" else 1.0
start_x = center_x - (count - 1) * pitch / 2.0
steel = (0.70, 0.78, 0.78)
dark = (0.18, 0.20, 0.20)
blue = (0.10, 0.45, 0.85)

def cyl_y(radius, length, cx, cy, cz, axis_sign):
    return Part.makeCylinder(
        radius,
        length,
        App.Vector(cx, cy, cz),
        App.Vector(0, axis_sign, 0),
    )

for i in range(count):
    px = start_x + i * pitch
    collar = cyl_y(collar_R, collar_L, px, front_y, z, sign)
    body = cyl_y(nozzle_R, nozzle_L, px, front_y + sign * collar_L, z, sign)
    tip = cyl_y(nozzle_R * 0.72, nozzle_L * 0.22, px, front_y + sign * (collar_L + nozzle_L), z, sign)

    collar_obj = doc.addObject("Part::Feature", prefix + "_FrontNozzle_Collar_" + str(i + 1))
    collar_obj.Shape = collar
    collar_obj.Label = prefix + "_FrontNozzle_Collar_" + str(i + 1)
    body_obj = doc.addObject("Part::Feature", prefix + "_FrontNozzle_Body_" + str(i + 1))
    body_obj.Shape = body
    body_obj.Label = prefix + "_FrontNozzle_Body_" + str(i + 1)
    tip_obj = doc.addObject("Part::Feature", prefix + "_FrontNozzle_Tip_" + str(i + 1))
    tip_obj.Shape = tip
    tip_obj.Label = prefix + "_FrontNozzle_Tip_" + str(i + 1)

    for obj, color in [(collar_obj, dark), (body_obj, steel), (tip_obj, blue)]:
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
    parser = argparse.ArgumentParser(description="Build the front protruding nozzle/connector row for the mold-machine family")
    parser.add_argument("--count", type=int, required=True)
    parser.add_argument("--pitch", type=float, required=True)
    parser.add_argument("--nozzle-R", "--nozzle_R", dest="nozzle_R", type=float, required=True)
    parser.add_argument("--nozzle-L", "--nozzle_L", dest="nozzle_L", type=float, required=True)
    parser.add_argument("--collar-R", "--collar_R", dest="collar_R", type=float, default=4.0)
    parser.add_argument("--collar-L", "--collar_L", dest="collar_L", type=float, default=4.0)
    parser.add_argument("--center-x", "--center_x", dest="center_x", type=float, default=0.0)
    parser.add_argument("--front-y", "--front_y", dest="front_y", type=float, required=True)
    parser.add_argument("--z", type=float, required=True)
    parser.add_argument("--direction", choices=["front", "back"], default="front")
    parser.add_argument("--name-prefix", "--name_prefix", dest="name_prefix", type=str, default="MoldMachine")
    args = parser.parse_args()

    if args.count <= 0:
        print("【执行失败】: count must be > 0.")
        return
    if min(args.pitch, args.nozzle_R, args.nozzle_L, args.collar_R, args.collar_L) <= 0:
        print("【执行失败】: pitch, radii, and lengths must be > 0.")
        return

    result = send_to_freecad(
        build_script(
            args.count,
            args.pitch,
            args.nozzle_R,
            args.nozzle_L,
            args.collar_R,
            args.collar_L,
            args.center_x,
            args.front_y,
            args.z,
            args.direction,
            args.name_prefix,
        )
    )
    print_result(result, f"【生成成功】: 已创建前侧喷嘴/接口排 '{args.name_prefix}_FrontNozzle_*'。")


if __name__ == "__main__":
    main()
