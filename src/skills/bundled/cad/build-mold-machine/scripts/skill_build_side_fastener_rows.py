from __future__ import annotations

import argparse

from freecad_utils import py_string, print_result, send_to_freecad


def build_script(
    cols: int,
    rows: int,
    pitch_x: float,
    pitch_z: float,
    screw_R: float,
    washer_R: float,
    head_H: float,
    center_x: float,
    face_y: float,
    center_z: float,
    side: str,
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
    if obj.Name.startswith(prefix + "_SideFastener_") or obj.Label.startswith(prefix + "_SideFastener_"):
        doc.removeObject(obj.Name)

cols = {cols}
rows = {rows}
pitch_x = {pitch_x}
pitch_z = {pitch_z}
screw_R = {screw_R}
washer_R = {washer_R}
head_H = {head_H}
center_x = {center_x}
face_y = {face_y}
center_z = {center_z}
side = {py_string(side)}

sign = -1.0 if side == "front" else 1.0
start_x = center_x - (cols - 1) * pitch_x / 2.0
start_z = center_z - (rows - 1) * pitch_z / 2.0
steel = (0.74, 0.76, 0.76)
dark = (0.12, 0.12, 0.12)

def cyl_y(radius, length, cx, cy, cz, axis_sign):
    return Part.makeCylinder(
        radius,
        length,
        App.Vector(cx, cy, cz),
        App.Vector(0, axis_sign, 0),
    )

idx = 0
for row in range(rows):
    for col in range(cols):
        idx += 1
        px = start_x + col * pitch_x
        pz = start_z + row * pitch_z
        washer = cyl_y(washer_R, head_H * 0.35, px, face_y, pz, sign)
        screw = cyl_y(screw_R, head_H, px, face_y + sign * head_H * 0.35, pz, sign)

        washer_obj = doc.addObject("Part::Feature", prefix + "_SideFastener_Washer_" + str(idx))
        washer_obj.Shape = washer
        washer_obj.Label = prefix + "_SideFastener_Washer_" + str(idx)
        screw_obj = doc.addObject("Part::Feature", prefix + "_SideFastener_Head_" + str(idx))
        screw_obj.Shape = screw
        screw_obj.Label = prefix + "_SideFastener_Head_" + str(idx)

        for obj, color in [(washer_obj, steel), (screw_obj, dark)]:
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
    parser = argparse.ArgumentParser(description="Build dense side screw/washer rows on the mold-machine front or back face")
    parser.add_argument("--cols", type=int, required=True)
    parser.add_argument("--rows", type=int, default=1)
    parser.add_argument("--pitch-x", "--pitch_x", dest="pitch_x", type=float, required=True)
    parser.add_argument("--pitch-z", "--pitch_z", dest="pitch_z", type=float, default=8.0)
    parser.add_argument("--screw-R", "--screw_R", dest="screw_R", type=float, required=True)
    parser.add_argument("--washer-R", "--washer_R", dest="washer_R", type=float, default=3.5)
    parser.add_argument("--head-H", "--head_H", dest="head_H", type=float, default=3.0)
    parser.add_argument("--center-x", "--center_x", dest="center_x", type=float, default=0.0)
    parser.add_argument("--face-y", "--face_y", dest="face_y", type=float, required=True)
    parser.add_argument("--center-z", "--center_z", dest="center_z", type=float, required=True)
    parser.add_argument("--side", choices=["front", "back"], default="front")
    parser.add_argument("--name-prefix", "--name_prefix", dest="name_prefix", type=str, default="MoldMachine")
    args = parser.parse_args()

    if args.cols <= 0 or args.rows <= 0:
        print("【执行失败】: rows/cols must be > 0.")
        return
    if min(args.pitch_x, args.pitch_z, args.screw_R, args.washer_R, args.head_H) <= 0:
        print("【执行失败】: pitch, radii, and head-H must be > 0.")
        return
    if args.washer_R <= args.screw_R:
        print("【执行失败】: washer-R should be larger than screw-R.")
        return

    result = send_to_freecad(
        build_script(
            args.cols,
            args.rows,
            args.pitch_x,
            args.pitch_z,
            args.screw_R,
            args.washer_R,
            args.head_H,
            args.center_x,
            args.face_y,
            args.center_z,
            args.side,
            args.name_prefix,
        )
    )
    print_result(result, f"【生成成功】: 已创建侧面螺钉排 '{args.name_prefix}_SideFastener_*'。")


if __name__ == "__main__":
    main()
