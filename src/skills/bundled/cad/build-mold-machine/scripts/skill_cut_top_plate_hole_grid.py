from __future__ import annotations

import argparse

from freecad_utils import py_string, print_result, send_to_freecad


def build_script(
    target: str,
    rows: int,
    cols: int,
    hole_R: float,
    pitch_x: float,
    pitch_y: float,
    center_x: float,
    center_y: float,
    z_min: float,
    cut_H: float,
    name: str,
) -> str:
    return f"""
import FreeCAD as App
import Part
import FreeCADGui as Gui

doc = App.activeDocument()
if not doc:
    print("Error: 找不到活动文档。")
else:
    target_name = {py_string(target)}
    final_name = {py_string(name)}
    target_obj = doc.getObject(target_name)
    if not target_obj:
        for item in doc.Objects:
            if item.Label == target_name:
                target_obj = item
                break

    if not target_obj:
        print("Error: 找不到顶板零件 " + target_name)
    else:
        old = doc.getObject(final_name)
        if old:
            doc.removeObject(final_name)

        rows = {rows}
        cols = {cols}
        hole_R = {hole_R}
        pitch_x = {pitch_x}
        pitch_y = {pitch_y}
        center_x = {center_x}
        center_y = {center_y}
        z_min = {z_min}
        cut_H = {cut_H}

        shape = target_obj.Shape.copy()
        shape.Placement = target_obj.Placement.multiply(shape.Placement)
        start_x = center_x - (cols - 1) * pitch_x / 2.0
        start_y = center_y - (rows - 1) * pitch_y / 2.0

        for row in range(rows):
            for col in range(cols):
                cx = start_x + col * pitch_x
                cy = start_y + row * pitch_y
                cutter = Part.makeCylinder(hole_R, cut_H)
                cutter.translate(App.Vector(cx, cy, z_min))
                shape = shape.cut(cutter)

        obj = doc.addObject("Part::Feature", final_name)
        obj.Shape = shape
        obj.Label = final_name
        obj.Placement = App.Placement()
        if obj.ViewObject:
            obj.ViewObject.ShapeColor = (1.0, 0.66, 0.0)
        target_obj.Visibility = False

        doc.recompute()
        try:
            Gui.ActiveDocument.ActiveView.viewIsometric()
            Gui.ActiveDocument.ActiveView.fitAll()
        except Exception:
            pass
        print("Success")
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Cut a rectangular small-hole grid into the mold-machine top plate")
    parser.add_argument("--target", type=str, required=True, help="top plate object name")
    parser.add_argument("--rows", type=int, required=True)
    parser.add_argument("--cols", type=int, required=True)
    parser.add_argument("--hole-R", "--hole_R", dest="hole_R", type=float, required=True)
    parser.add_argument("--pitch-x", "--pitch_x", dest="pitch_x", type=float, required=True)
    parser.add_argument("--pitch-y", "--pitch_y", dest="pitch_y", type=float, required=True)
    parser.add_argument("--center-x", "--center_x", dest="center_x", type=float, default=0.0)
    parser.add_argument("--center-y", "--center_y", dest="center_y", type=float, default=0.0)
    parser.add_argument("--z-min", "--z_min", dest="z_min", type=float, required=True, help="cutter bottom z")
    parser.add_argument("--cut-H", "--cut_H", dest="cut_H", type=float, required=True, help="cutter height")
    parser.add_argument("--name", type=str, default="Top_Plate_Hole_Grid")
    args = parser.parse_args()

    if args.rows <= 0 or args.cols <= 0:
        print("【执行失败】: rows/cols must be > 0.")
        return
    if min(args.hole_R, args.pitch_x, args.pitch_y, args.cut_H) <= 0:
        print("【执行失败】: hole-R/pitch/cut-H must be > 0.")
        return

    result = send_to_freecad(
        build_script(
            args.target,
            args.rows,
            args.cols,
            args.hole_R,
            args.pitch_x,
            args.pitch_y,
            args.center_x,
            args.center_y,
            args.z_min,
            args.cut_H,
            args.name,
        )
    )
    print_result(result, f"【切孔成功】: 已在顶板 '{args.target}' 上创建孔阵列 '{args.name}'。")


if __name__ == "__main__":
    main()
