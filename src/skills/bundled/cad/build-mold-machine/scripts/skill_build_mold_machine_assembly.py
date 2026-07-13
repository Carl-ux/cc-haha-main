from __future__ import annotations

import argparse

from freecad_utils import py_string, print_result, send_to_freecad


def build_script(
    L: float,
    W: float,
    top_H: float,
    core_H: float,
    base_H: float,
    top_rows: int,
    top_cols: int,
    top_hole_R: float,
    nozzle_count: int,
    guide_post_count: int,
    side_fastener_cols: int,
    side_fastener_rows: int,
    x: float,
    y: float,
    z: float,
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
top_rows = {top_rows}
top_cols = {top_cols}
top_hole_R = {top_hole_R}
nozzle_count = {nozzle_count}
guide_post_count = {guide_post_count}
side_fastener_cols = {side_fastener_cols}
side_fastener_rows = {side_fastener_rows}
x = {x}
y = {y}
z = {z}

yellow = (1.0, 0.66, 0.0)
orange = (0.90, 0.42, 0.0)
steel = (0.62, 0.68, 0.70)
dark_steel = (0.32, 0.36, 0.38)
pin_steel = (0.70, 0.78, 0.78)
dark = (0.12, 0.12, 0.12)
blue = (0.10, 0.45, 0.85)

base_z = z
core_z = base_z + base_H
top_z = core_z + core_H
top_surface_z = top_z + top_H
front_face_y = y - W / 2.0
back_face_y = y + W / 2.0
front_module_y = front_face_y - W * 0.045

def add_box(name, length, width, height, cx, cy, bottom_z, color):
    shape = Part.makeBox(length, width, height)
    shape.translate(App.Vector(cx - length / 2.0, cy - width / 2.0, bottom_z))
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = shape
    obj.Label = name
    if obj.ViewObject:
        obj.ViewObject.ShapeColor = color
    return obj

def add_cylinder(name, radius, height, base_point, axis, color):
    shape = Part.makeCylinder(radius, height, base_point, axis)
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = shape
    obj.Label = name
    if obj.ViewObject:
        obj.ViewObject.ShapeColor = color
    return obj

def cut_top_holes(top_shape):
    cyl_h = top_H + 2.0
    pitch_x = min(L * 0.075, 24.0)
    pitch_y = min(W * 0.085, 14.0)
    start_x = x - (top_cols - 1) * pitch_x / 2.0
    start_y = y - (top_rows - 1) * pitch_y / 2.0
    shape = top_shape
    for row in range(top_rows):
        for col in range(top_cols):
            cx = start_x + col * pitch_x
            cy = start_y + row * pitch_y
            cutter = Part.makeCylinder(top_hole_R, cyl_h, App.Vector(cx, cy, top_z - 1.0), App.Vector(0, 0, 1))
            shape = shape.cut(cutter)
    return shape

# Bottom pads and rails.
rear_rail = add_box(prefix + "_Rear_Base_Rail", L, W * 0.20, base_H, x, y + W * 0.29, base_z, orange)
pad_count = 3
pad_gap = L * 0.018
pad_width = W * 0.26
pad_L = (L - pad_gap * (pad_count - 1)) / pad_count
start_pad_x = x - L / 2.0 + pad_L / 2.0
for i in range(pad_count):
    px = start_pad_x + i * (pad_L + pad_gap)
    add_box(prefix + "_Front_Base_Pad_" + str(i + 1), pad_L, pad_width, base_H, px, y - W * 0.33, base_z, orange)

# Steel core and front manifold face.
add_box(prefix + "_Core_Block", L * 0.94, W * 0.46, core_H, x, y - W * 0.05, core_z, steel)
add_box(prefix + "_Front_Manifold_Face", L * 0.90, W * 0.08, core_H * 0.72, x, y - W * 0.31, core_z + core_H * 0.14, dark_steel)
add_box(prefix + "_Front_Orange_Clamp", L * 0.90, W * 0.07, core_H * 0.86, x, front_module_y, core_z + core_H * 0.07, orange)

# Top plate with hole grid in the same coordinate frame.
top_shape = Part.makeBox(L, W, top_H)
top_shape.translate(App.Vector(x - L / 2.0, y - W / 2.0, top_z))
top_shape = cut_top_holes(top_shape)
top_obj = doc.addObject("Part::Feature", prefix + "_Top_Plate_Holed")
top_obj.Shape = top_shape
top_obj.Label = prefix + "_Top_Plate_Holed"
if top_obj.ViewObject:
    top_obj.ViewObject.ShapeColor = yellow

# Guide posts sit exactly on top of the top plate.
post_R = max(4.0, min(L, W) * 0.04)
post_H = top_H * 1.65
post_base_R = post_R * 1.45
post_base_H = max(4.0, top_H * 0.18)
mx = L * 0.10
my = W * 0.12
if guide_post_count == 2:
    post_points = [
        (x - L / 2.0 + mx, y + W / 2.0 - my),
        (x + L / 2.0 - mx, y + W / 2.0 - my),
    ]
else:
    post_points = [
        (x - L / 2.0 + mx, y + W / 2.0 - my),
        (x + L / 2.0 - mx, y + W / 2.0 - my),
        (x - L / 2.0 + mx, y - W / 2.0 + my),
        (x + L / 2.0 - mx, y - W / 2.0 + my),
    ]
for idx, (px, py) in enumerate(post_points, start=1):
    add_cylinder(prefix + "_GuidePost_Base_" + str(idx), post_base_R, post_base_H, App.Vector(px, py, top_surface_z), App.Vector(0, 0, 1), dark)
    add_cylinder(prefix + "_GuidePost_" + str(idx), post_R, post_H, App.Vector(px, py, top_surface_z + post_base_H), App.Vector(0, 0, 1), pin_steel)
    add_cylinder(prefix + "_GuidePost_Band_A_" + str(idx), post_R * 1.04, post_H * 0.08, App.Vector(px, py, top_surface_z + post_base_H + post_H * 0.36), App.Vector(0, 0, 1), dark)
    add_cylinder(prefix + "_GuidePost_Band_B_" + str(idx), post_R * 1.04, post_H * 0.08, App.Vector(px, py, top_surface_z + post_base_H + post_H * 0.66), App.Vector(0, 0, 1), dark)

# Front nozzle row is anchored to the orange/front manifold face.
if nozzle_count > 0:
    nozzle_pitch = min(L * 0.085, 30.0)
    nozzle_R = max(2.2, min(L, W) * 0.018)
    collar_R = nozzle_R * 1.45
    collar_L = max(3.0, W * 0.025)
    nozzle_L = max(18.0, W * 0.18)
    row_start_x = x - (nozzle_count - 1) * nozzle_pitch / 2.0
    nz = core_z + core_H * 0.50
    for i in range(nozzle_count):
        px = row_start_x + i * nozzle_pitch
        face_y = front_module_y - W * 0.035
        add_cylinder(prefix + "_FrontNozzle_Collar_" + str(i + 1), collar_R, collar_L, App.Vector(px, face_y, nz), App.Vector(0, -1, 0), dark)
        add_cylinder(prefix + "_FrontNozzle_Body_" + str(i + 1), nozzle_R, nozzle_L, App.Vector(px, face_y - collar_L, nz), App.Vector(0, -1, 0), pin_steel)
        add_cylinder(prefix + "_FrontNozzle_Tip_" + str(i + 1), nozzle_R * 0.72, nozzle_L * 0.22, App.Vector(px, face_y - collar_L - nozzle_L, nz), App.Vector(0, -1, 0), blue)

# Side/front fastener rows are anchored to the dark manifold face.
if side_fastener_cols > 0 and side_fastener_rows > 0:
    fast_pitch_x = min(L * 0.072, 24.0)
    fast_pitch_z = max(7.0, core_H * 0.24)
    screw_R = max(1.2, min(L, W) * 0.009)
    washer_R = screw_R * 2.0
    head_H = max(2.6, W * 0.02)
    start_x = x - (side_fastener_cols - 1) * fast_pitch_x / 2.0
    start_z = core_z + core_H * 0.50 - (side_fastener_rows - 1) * fast_pitch_z / 2.0
    face_y = y - W * 0.35
    idx = 0
    for row in range(side_fastener_rows):
        for col in range(side_fastener_cols):
            idx += 1
            px = start_x + col * fast_pitch_x
            pz = start_z + row * fast_pitch_z
            add_cylinder(prefix + "_SideFastener_Washer_" + str(idx), washer_R, head_H * 0.35, App.Vector(px, face_y, pz), App.Vector(0, -1, 0), pin_steel)
            add_cylinder(prefix + "_SideFastener_Head_" + str(idx), screw_R, head_H, App.Vector(px, face_y - head_H * 0.35, pz), App.Vector(0, -1, 0), dark)

doc.recompute()
try:
    Gui.ActiveDocument.ActiveView.viewIsometric()
    Gui.ActiveDocument.ActiveView.fitAll()
except Exception:
    pass
print("Success")
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a coordinated mold-machine assembly in one consistent coordinate frame")
    parser.add_argument("--L", type=float, required=True)
    parser.add_argument("--W", type=float, required=True)
    parser.add_argument("--top-H", "--top_H", dest="top_H", type=float, required=True)
    parser.add_argument("--core-H", "--core_H", dest="core_H", type=float, required=True)
    parser.add_argument("--base-H", "--base_H", dest="base_H", type=float, required=True)
    parser.add_argument("--top-rows", "--top_rows", dest="top_rows", type=int, default=3)
    parser.add_argument("--top-cols", "--top_cols", dest="top_cols", type=int, default=8)
    parser.add_argument("--top-hole-R", "--top_hole_R", dest="top_hole_R", type=float, default=1.4)
    parser.add_argument("--nozzle-count", "--nozzle_count", dest="nozzle_count", type=int, default=8)
    parser.add_argument("--guide-post-count", "--guide_post_count", dest="guide_post_count", type=int, choices=[2, 4], default=2)
    parser.add_argument("--side-fastener-cols", "--side_fastener_cols", dest="side_fastener_cols", type=int, default=10)
    parser.add_argument("--side-fastener-rows", "--side_fastener_rows", dest="side_fastener_rows", type=int, default=2)
    parser.add_argument("--x", type=float, default=0.0)
    parser.add_argument("--y", type=float, default=0.0)
    parser.add_argument("--z", type=float, default=0.0)
    parser.add_argument("--name-prefix", "--name_prefix", dest="name_prefix", type=str, default="MoldMachine")
    args = parser.parse_args()

    if min(args.L, args.W, args.top_H, args.core_H, args.base_H, args.top_hole_R) <= 0:
        print("【执行失败】: L/W/top-H/core-H/base-H/top-hole-R must be > 0.")
        return
    if args.top_rows <= 0 or args.top_cols <= 0:
        print("【执行失败】: top rows/cols must be > 0.")
        return
    if args.nozzle_count < 0 or args.side_fastener_cols < 0 or args.side_fastener_rows < 0:
        print("【执行失败】: counts must be >= 0.")
        return

    result = send_to_freecad(
        build_script(
            args.L,
            args.W,
            args.top_H,
            args.core_H,
            args.base_H,
            args.top_rows,
            args.top_cols,
            args.top_hole_R,
            args.nozzle_count,
            args.guide_post_count,
            args.side_fastener_cols,
            args.side_fastener_rows,
            args.x,
            args.y,
            args.z,
            args.name_prefix,
        )
    )
    print_result(result, f"【生成成功】: 已创建一体化模具机装配体 '{args.name_prefix}'。")


if __name__ == "__main__":
    main()
