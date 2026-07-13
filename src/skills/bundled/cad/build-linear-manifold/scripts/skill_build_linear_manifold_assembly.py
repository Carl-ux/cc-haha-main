from __future__ import annotations

import argparse

from freecad_utils import py_string, print_result, send_to_freecad


def build_script(
    L: float,
    W: float,
    H: float,
    nozzle_count: int,
    nozzle_R: float,
    nozzle_L: float,
    fastener_cols: int,
    fastener_rows: int,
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
H = {H}
nozzle_count = {nozzle_count}
nozzle_R = {nozzle_R}
nozzle_L = {nozzle_L}
fastener_cols = {fastener_cols}
fastener_rows = {fastener_rows}
x = {x}
y = {y}
z = {z}

steel = (0.62, 0.68, 0.70)
dark_steel = (0.30, 0.34, 0.35)
pin_steel = (0.70, 0.78, 0.78)
dark = (0.12, 0.12, 0.12)
blue = (0.08, 0.42, 0.80)
yellow = (1.0, 0.70, 0.05)

front_y = y - W / 2.0
back_y = y + W / 2.0
top_z = z + H
center_z = z + H / 2.0

def add_box(name, length, width, height, cx, cy, bottom_z, color):
    shape = Part.makeBox(length, width, height)
    shape.translate(App.Vector(cx - length / 2.0, cy - width / 2.0, bottom_z))
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = shape
    obj.Label = name
    if obj.ViewObject:
        obj.ViewObject.ShapeColor = color
    return obj

def add_cyl(name, radius, height, base_point, axis, color):
    shape = Part.makeCylinder(radius, height, base_point, axis)
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = shape
    obj.Label = name
    if obj.ViewObject:
        obj.ViewObject.ShapeColor = color
    return obj

# Main long manifold body and darker front face strip.
add_box(prefix + "_Body", L, W, H, x, y, z, steel)
add_box(prefix + "_Front_Face_Strip", L * 0.96, W * 0.09, H * 0.72, x, front_y - W * 0.045, z + H * 0.14, dark_steel)
add_box(prefix + "_Back_Cap_Rail", L * 0.96, W * 0.08, H * 0.28, x, back_y + W * 0.04, z + H * 0.58, dark_steel)

# End caps / mounting blocks.
end_block_L = max(8.0, L * 0.055)
add_box(prefix + "_Left_End_Block", end_block_L, W * 1.05, H * 0.92, x - L / 2.0 - end_block_L / 2.0, y, z + H * 0.04, dark_steel)
add_box(prefix + "_Right_End_Block", end_block_L, W * 1.05, H * 0.92, x + L / 2.0 + end_block_L / 2.0, y, z + H * 0.04, dark_steel)

# Top/back nozzle row, leaning visually like the left module in the reference.
if nozzle_count > 0:
    pitch = L * 0.78 / max(nozzle_count - 1, 1)
    start_x = x - pitch * (nozzle_count - 1) / 2.0
    collar_R = nozzle_R * 1.35
    collar_H = max(3.0, H * 0.16)
    tilt_axis = App.Vector(0, 0.58, 1).normalize()
    for i in range(nozzle_count):
        px = start_x + i * pitch
        base = App.Vector(px, y + W * 0.12, top_z - 1.0)
        add_cyl(prefix + "_Nozzle_Collar_" + str(i + 1), collar_R, collar_H, base, App.Vector(0, 0, 1), dark)
        add_cyl(prefix + "_Nozzle_Post_" + str(i + 1), nozzle_R, nozzle_L, App.Vector(px, y + W * 0.12, top_z + collar_H - 1.0), tilt_axis, pin_steel)
        add_cyl(prefix + "_Nozzle_Band_A_" + str(i + 1), nozzle_R * 1.03, nozzle_L * 0.08, App.Vector(px, y + W * 0.12, top_z + collar_H + nozzle_L * 0.34), tilt_axis, dark)
        add_cyl(prefix + "_Nozzle_Band_B_" + str(i + 1), nozzle_R * 1.03, nozzle_L * 0.08, App.Vector(px, y + W * 0.12, top_z + collar_H + nozzle_L * 0.62), tilt_axis, dark)

# Front screw rows on the dark face.
if fastener_cols > 0 and fastener_rows > 0:
    pitch_x = L * 0.82 / max(fastener_cols - 1, 1)
    pitch_z = H * 0.28 / max(fastener_rows - 1, 1) if fastener_rows > 1 else H * 0.22
    start_x = x - pitch_x * (fastener_cols - 1) / 2.0
    start_z = center_z - pitch_z * (fastener_rows - 1) / 2.0
    screw_R = max(1.1, H * 0.045)
    washer_R = screw_R * 1.9
    head_H = max(2.2, W * 0.09)
    idx = 0
    for row in range(fastener_rows):
        for col in range(fastener_cols):
            idx += 1
            px = start_x + col * pitch_x
            pz = start_z + row * pitch_z
            add_cyl(prefix + "_FrontFastener_Washer_" + str(idx), washer_R, head_H * 0.35, App.Vector(px, front_y - W * 0.09, pz), App.Vector(0, -1, 0), pin_steel)
            add_cyl(prefix + "_FrontFastener_Head_" + str(idx), screw_R, head_H, App.Vector(px, front_y - W * 0.09 - head_H * 0.35, pz), App.Vector(0, -1, 0), dark)

# Small blue auxiliary ports between fastener rows.
port_count = max(0, min(fastener_cols, nozzle_count))
if port_count > 0:
    pitch = L * 0.70 / max(port_count - 1, 1)
    start_x = x - pitch * (port_count - 1) / 2.0
    port_R = max(1.0, H * 0.04)
    for i in range(port_count):
        px = start_x + i * pitch
        pz = z + H * 0.32
        add_cyl(prefix + "_Blue_Port_" + str(i + 1), port_R, W * 0.08, App.Vector(px, front_y - W * 0.12, pz), App.Vector(0, -1, 0), blue)

# Small yellow locator dots near both ends.
for i, px in enumerate([x - L * 0.44, x + L * 0.44], start=1):
    add_cyl(prefix + "_Yellow_Locator_" + str(i), max(1.0, H * 0.035), W * 0.06, App.Vector(px, front_y - W * 0.13, z + H * 0.70), App.Vector(0, -1, 0), yellow)

doc.recompute()
try:
    Gui.ActiveDocument.ActiveView.viewIsometric()
    Gui.ActiveDocument.ActiveView.fitAll()
except Exception:
    pass
print("Success")
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the standalone linear manifold/nozzle-row module from the left side of the reference")
    parser.add_argument("--L", type=float, required=True)
    parser.add_argument("--W", type=float, required=True)
    parser.add_argument("--H", type=float, required=True)
    parser.add_argument("--nozzle-count", "--nozzle_count", dest="nozzle_count", type=int, default=8)
    parser.add_argument("--nozzle-R", "--nozzle_R", dest="nozzle_R", type=float, default=3.0)
    parser.add_argument("--nozzle-L", "--nozzle_L", dest="nozzle_L", type=float, default=26.0)
    parser.add_argument("--fastener-cols", "--fastener_cols", dest="fastener_cols", type=int, default=10)
    parser.add_argument("--fastener-rows", "--fastener_rows", dest="fastener_rows", type=int, default=2)
    parser.add_argument("--x", type=float, default=0.0)
    parser.add_argument("--y", type=float, default=0.0)
    parser.add_argument("--z", type=float, default=0.0)
    parser.add_argument("--name-prefix", "--name_prefix", dest="name_prefix", type=str, default="LinearManifold")
    args = parser.parse_args()

    if min(args.L, args.W, args.H, args.nozzle_R, args.nozzle_L) <= 0:
        print("【执行失败】: L/W/H/nozzle-R/nozzle-L must be > 0.")
        return
    if args.nozzle_count < 0 or args.fastener_cols < 0 or args.fastener_rows < 0:
        print("【执行失败】: counts must be >= 0.")
        return

    result = send_to_freecad(
        build_script(
            args.L,
            args.W,
            args.H,
            args.nozzle_count,
            args.nozzle_R,
            args.nozzle_L,
            args.fastener_cols,
            args.fastener_rows,
            args.x,
            args.y,
            args.z,
            args.name_prefix,
        )
    )
    print_result(result, f"【生成成功】: 已创建线性 manifold 模块 '{args.name_prefix}'。")


if __name__ == "__main__":
    main()
