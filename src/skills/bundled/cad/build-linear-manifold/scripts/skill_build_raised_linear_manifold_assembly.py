from __future__ import annotations

import argparse

from freecad_utils import py_string, print_result, send_to_freecad


def build_script(
    L: float,
    beam_D: float,
    beam_H: float,
    stand_H: float,
    station_count: int,
    pin_R: float,
    pin_L: float,
    support_drop: float,
    station_pitch: float,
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
beam_D = {beam_D}
beam_H = {beam_H}
stand_H = {stand_H}
station_count = {station_count}
pin_R = {pin_R}
pin_L = {pin_L}
support_drop = {support_drop}
station_pitch = {station_pitch}
fastener_rows = {fastener_rows}
x = {x}
y = {y}
z = {z}

steel = (0.62, 0.68, 0.70)
light_steel = (0.76, 0.84, 0.84)
dark_steel = (0.28, 0.32, 0.33)
black = (0.08, 0.08, 0.08)
blue = (0.06, 0.36, 0.78)
yellow = (1.0, 0.72, 0.04)
red = (0.90, 0.06, 0.04)

beam_z = z + stand_H
beam_top_z = beam_z + beam_H
front_y = y - beam_D / 2.0
back_y = y + beam_D / 2.0

def add_box(name, length, depth, height, cx, cy, bottom_z, color):
    shape = Part.makeBox(length, depth, height)
    shape.translate(App.Vector(cx - length / 2.0, cy - depth / 2.0, bottom_z))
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

# Raised main beam: this is the long gray manifold bar in the reference.
add_box(prefix + "_Raised_Beam", L, beam_D, beam_H, x, y, beam_z, steel)
add_box(prefix + "_Front_Face_Plate", L * 0.96, beam_D * 0.10, beam_H * 0.72, x, front_y - beam_D * 0.045, beam_z + beam_H * 0.14, dark_steel)
add_box(prefix + "_Top_Back_Rail", L * 0.96, beam_D * 0.16, beam_H * 0.16, x, back_y + beam_D * 0.02, beam_top_z - beam_H * 0.10, dark_steel)

# Two side stand plates make the part visibly "架起来".
stand_T = max(8.0, L * 0.055)
stand_D = beam_D * 1.35
stand_extra_top = beam_H * 0.18
left_stand_x = x - L / 2.0 + stand_T / 2.0
right_stand_x = x + L / 2.0 - stand_T / 2.0
for side_name, sx in [("Left", left_stand_x), ("Right", right_stand_x)]:
    add_box(prefix + "_" + side_name + "_Stand_Plate", stand_T, stand_D, stand_H + stand_extra_top, sx, y, z, steel)
    # Bracket face screw and a small red locator on each support plate.
    add_cyl(prefix + "_" + side_name + "_Stand_Bolt", max(1.4, beam_H * 0.045), beam_D * 0.10, App.Vector(sx, front_y - beam_D * 0.12, z + stand_H * 0.42), App.Vector(0, -1, 0), black)
    add_cyl(prefix + "_" + side_name + "_Stand_Red_Pin", max(0.9, beam_H * 0.030), beam_D * 0.08, App.Vector(sx - stand_T * 0.18, front_y - beam_D * 0.13, z + stand_H * 0.24), App.Vector(0, -1, 0), red)

# A thin rear/top tie rail, visible from the second reference angle.
add_box(prefix + "_Rear_Tie_Rail", L * 0.88, beam_D * 0.10, beam_H * 0.12, x, back_y + beam_D * 0.11, beam_z + beam_H * 0.72, dark_steel)

# Horizontal single pin/nozzle row. Each pin is anchored to the front face and
# has a small support foot under its midsection, as in the reference.
if station_count > 0:
    if station_pitch <= 0:
        station_pitch = L * 0.76 / max(station_count - 1, 1)
    start_x = x - (station_count - 1) * station_pitch / 2.0
    collar_R = pin_R * 1.35
    collar_L = max(3.0, beam_D * 0.12)
    band_L = pin_L * 0.075
    pin_z = beam_z + beam_H * 0.54
    mount_face_y = front_y - beam_D * 0.06
    for col in range(station_count):
        idx = col + 1
        px = start_x + col * station_pitch
        add_cyl(prefix + "_Pin_Collar_" + str(idx), collar_R, collar_L, App.Vector(px, mount_face_y, pin_z), App.Vector(0, -1, 0), black)
        add_cyl(prefix + "_Pin_Body_" + str(idx), pin_R, pin_L, App.Vector(px, mount_face_y - collar_L, pin_z), App.Vector(0, -1, 0), light_steel)
        add_cyl(prefix + "_Pin_Band_A_" + str(idx), pin_R * 1.04, band_L, App.Vector(px, mount_face_y - collar_L - pin_L * 0.36, pin_z), App.Vector(0, -1, 0), black)
        add_cyl(prefix + "_Pin_Band_B_" + str(idx), pin_R * 1.04, band_L, App.Vector(px, mount_face_y - collar_L - pin_L * 0.66, pin_z), App.Vector(0, -1, 0), black)
        add_cyl(prefix + "_Pin_Tip_Ring_" + str(idx), pin_R * 0.62, band_L, App.Vector(px, mount_face_y - collar_L - pin_L, pin_z), App.Vector(0, -1, 0), dark_steel)

    # One integrated comb-like support rail sits under the pin midsections.
    # The raised pads are connected to the rail, like battlements on a wall.
    merlon_L = max(pin_R * 2.2, station_pitch * 0.22)
    support_D = max(5.0, beam_D * 0.22)
    rail_H = max(4.0, support_drop * 0.42)
    merlon_H = max(3.5, support_drop * 0.58)
    support_y = mount_face_y - collar_L - pin_L * 0.48 - support_D / 2.0
    support_top_z = pin_z - pin_R * 0.62
    rail_z = support_top_z - rail_H - merlon_H
    rail_L = min(L * 0.86, (station_count - 1) * station_pitch + merlon_L * 1.35)
    add_box(prefix + "_Pin_Support_Rail", rail_L, support_D, rail_H, x, support_y, rail_z, steel)
    add_box(prefix + "_Pin_Support_Front_Lip", rail_L, support_D * 0.30, rail_H + merlon_H * 0.35, x, support_y - support_D * 0.36, rail_z, dark_steel)
    for col in range(station_count):
        px = start_x + col * station_pitch
        add_box(prefix + "_Pin_Support_Merlon_" + str(col + 1), merlon_L, support_D, merlon_H, px, support_y, rail_z + rail_H, steel)
        add_box(prefix + "_Pin_Support_TopPad_" + str(col + 1), merlon_L * 1.05, support_D * 0.86, max(1.1, pin_R * 0.32), px, support_y, support_top_z - max(1.1, pin_R * 0.32), dark_steel)
    for col in range(max(0, station_count - 1)):
        gap_x = start_x + (col + 0.5) * station_pitch
        add_cyl(prefix + "_Pin_Support_Rail_Bolt_" + str(col + 1), max(0.65, pin_R * 0.22), support_D * 0.32, App.Vector(gap_x, support_y - support_D * 0.28, rail_z + rail_H * 0.55), App.Vector(0, -1, 0), black)

    # A small mounting pad on the front face visually ties the collar to the beam.
    saddle_L = max(pin_R * 2.6, station_pitch * 0.24)
    saddle_D = max(3.0, beam_D * 0.10)
    saddle_H = pin_R * 3.1
    saddle_y = mount_face_y - saddle_D / 2.0
    saddle_z = pin_z - saddle_H / 2.0
    for col in range(station_count):
        px = start_x + col * station_pitch
        add_box(prefix + "_Pin_FaceMount_" + str(col + 1), saddle_L, saddle_D, saddle_H, px, saddle_y, saddle_z, dark_steel)

# Front face screw/washer rows on the long bar.
if station_count > 0 and fastener_rows > 0:
    fast_pitch = station_pitch
    start_x = x - (station_count - 1) * fast_pitch / 2.0
    screw_R = max(1.0, beam_H * 0.042)
    washer_R = screw_R * 2.0
    head_H = max(2.2, beam_D * 0.09)
    fast_center_z = beam_z + beam_H * 0.31
    fast_gap_z = max(support_drop * 0.55, beam_H * 0.18)
    idx = 0
    for row in range(fastener_rows):
        pz = fast_center_z + (row - (fastener_rows - 1) / 2.0) * fast_gap_z
        for col in range(station_count):
            idx += 1
            px = start_x + col * fast_pitch
            add_cyl(prefix + "_Face_Washer_" + str(idx), washer_R, head_H * 0.35, App.Vector(px, front_y - beam_D * 0.12, pz), App.Vector(0, -1, 0), light_steel)
            add_cyl(prefix + "_Face_Screw_" + str(idx), screw_R, head_H, App.Vector(px, front_y - beam_D * 0.12 - head_H * 0.35, pz), App.Vector(0, -1, 0), black)

# Smaller top and bottom dot rows on the face, matching the dense detail in the reference.
detail_count = max(2, station_count + 1)
detail_pitch = L * 0.80 / max(detail_count - 1, 1)
detail_start_x = x - detail_pitch * (detail_count - 1) / 2.0
for row_name, pz, color in [
    ("TopDot", beam_z + beam_H * 0.82, black),
    ("BottomDot", beam_z + beam_H * 0.18, black),
]:
    for i in range(detail_count):
        px = detail_start_x + i * detail_pitch
        add_cyl(prefix + "_" + row_name + "_" + str(i + 1), max(0.75, beam_H * 0.025), beam_D * 0.06, App.Vector(px, front_y - beam_D * 0.135, pz), App.Vector(0, -1, 0), color)

# Colored auxiliary ports and yellow locators.
port_count = max(2, min(station_count, 8))
port_pitch = L * 0.70 / max(port_count - 1, 1)
port_start_x = x - port_pitch * (port_count - 1) / 2.0
for i in range(port_count):
    px = port_start_x + i * port_pitch
    add_cyl(prefix + "_Blue_Port_" + str(i + 1), max(0.9, beam_H * 0.030), beam_D * 0.08, App.Vector(px, front_y - beam_D * 0.16, beam_z + beam_H * 0.34), App.Vector(0, -1, 0), blue)
for i, px in enumerate([x - L * 0.43, x + L * 0.43], start=1):
    add_cyl(prefix + "_Yellow_Locator_" + str(i), max(0.9, beam_H * 0.030), beam_D * 0.08, App.Vector(px, front_y - beam_D * 0.17, beam_z + beam_H * 0.70), App.Vector(0, -1, 0), yellow)

doc.recompute()
try:
    Gui.ActiveDocument.ActiveView.viewIsometric()
    Gui.ActiveDocument.ActiveView.fitAll()
except Exception:
    pass
print("Success")
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Build V2 raised linear manifold module based on the two-view reference")
    parser.add_argument("--L", type=float, required=True, help="main beam length")
    parser.add_argument("--beam-D", "--beam_D", dest="beam_D", type=float, required=True, help="beam depth along Y")
    parser.add_argument("--beam-H", "--beam_H", dest="beam_H", type=float, required=True, help="beam height")
    parser.add_argument("--stand-H", "--stand_H", dest="stand_H", type=float, required=True, help="height that raises the beam above ground")
    parser.add_argument("--station-count", "--station_count", dest="station_count", type=int, default=8, help="number of repeated pin/nozzle stations")
    parser.add_argument("--pin-R", "--pin_R", dest="pin_R", type=float, default=3.0)
    parser.add_argument("--pin-L", "--pin_L", dest="pin_L", type=float, default=34.0)
    parser.add_argument("--support-drop", "--support_drop", dest="support_drop", type=float, default=10.0, help="height of the support foot below each pin")
    parser.add_argument("--pin-row-gap", "--pin_row_gap", dest="pin_row_gap_legacy", type=float, default=None, help=argparse.SUPPRESS)
    parser.add_argument("--station-pitch", "--station_pitch", dest="station_pitch", type=float, default=0.0, help="0 means derive from L")
    parser.add_argument("--fastener-rows", "--fastener_rows", dest="fastener_rows", type=int, default=1)
    parser.add_argument("--x", type=float, default=0.0)
    parser.add_argument("--y", type=float, default=0.0)
    parser.add_argument("--z", type=float, default=0.0)
    parser.add_argument("--name-prefix", "--name_prefix", dest="name_prefix", type=str, default="RaisedManifold")
    args = parser.parse_args()

    support_drop = args.pin_row_gap_legacy if args.pin_row_gap_legacy is not None else args.support_drop
    if min(args.L, args.beam_D, args.beam_H, args.stand_H, args.pin_R, args.pin_L, support_drop) <= 0:
        print("【执行失败】: dimensions, pin-R, pin-L, and support-drop must be > 0.")
        return
    if args.station_count <= 0:
        print("【执行失败】: station-count must be > 0.")
        return
    if args.fastener_rows <= 0:
        print("【执行失败】: fastener-rows must be > 0.")
        return

    result = send_to_freecad(
        build_script(
            args.L,
            args.beam_D,
            args.beam_H,
            args.stand_H,
            args.station_count,
            args.pin_R,
            args.pin_L,
            support_drop,
            args.station_pitch,
            args.fastener_rows,
            args.x,
            args.y,
            args.z,
            args.name_prefix,
        )
    )
    print_result(result, f"【生成成功】: 已创建 V2 架空线性 manifold 模块 '{args.name_prefix}'。")


if __name__ == "__main__":
    main()
