#!/usr/bin/env python3
"""Build an approximate, complete-looking J26003 model in FreeCAD.

This skill is intentionally visual/constructive rather than a strict NX replay:
it fills the known gaps left by unparameterized B-Rep/UDF features with
FreeCAD-native primitives and cuts.
"""

from __future__ import annotations

import argparse
import json
import socket
import sys
import time
from pathlib import Path
from typing import Any


def str_to_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


def send_to_freecad(code: str, host: str = "127.0.0.1", port: int = 10430) -> str:
    last_error: Exception | None = None
    for attempt in range(3):
        client = None
        try:
            client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client.settimeout(180)
            client.connect((host, port))
            client.sendall(code.encode("utf-8"))
            try:
                client.shutdown(socket.SHUT_WR)
            except Exception:
                pass
            chunks = []
            while True:
                chunk = client.recv(65536)
                if not chunk:
                    break
                chunks.append(chunk)
            client.close()
            return b"".join(chunks).decode("utf-8", errors="replace")
        except Exception as exc:
            last_error = exc
            try:
                if client is not None:
                    client.close()
            except Exception:
                pass
            if attempt < 2:
                time.sleep(0.8 * (attempt + 1))
    return f"Error: could not connect to FreeCAD macro server: {last_error}"


def py_str(value: object) -> str:
    return repr(str(value))


def parse_json_value(raw: str, default: Any) -> Any:
    text = str(raw or "").strip()
    if not text:
        return default
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return default


def parse_number_list(raw: str, default: list[float]) -> list[float]:
    value = parse_json_value(raw, None)
    if isinstance(value, list):
        try:
            return [float(item) for item in value]
        except (TypeError, ValueError):
            return default
    return default


def default_model_params() -> dict[str, Any]:
    return {
        "block_length": 220.0,
        "block_depth": 96.0,
        "block_height": 118.0,
        "block_bottom_z": 118.0,
        "front_window_enabled": True,
        "front_window_x": -70.0,
        "front_window_width": 38.0,
        "front_window_depth": 72.0,
        "front_window_height": 50.0,
        "front_window_bottom_offset": 36.0,
        "right_slot_enabled": True,
        "right_slot_x": 78.0,
        "right_slot_width": 18.0,
        "right_slot_depth": 32.0,
        "right_slot_height": 18.0,
        "right_slot_bottom_offset": 40.0,
        "bottom_center_notch_enabled": True,
        "top_center_notch_enabled": True,
        "top_end_notch_count": 2,
        "front_small_hole_count": 7,
        "front_small_hole_rows": 2,
        "front_small_hole_radius": 3.1,
        "front_small_hole_pitch": 19.0,
        "front_small_hole_row_pitch": 35.0,
        "front_small_hole_center_x": 0.0,
        "front_small_hole_center_offset_z": 60.5,
        "front_small_hole_skip_window": True,
        "front_large_hole_count": 7,
        "front_large_hole_radius": 5.0,
        "front_large_counterbore_radius": 8.0,
        "front_large_counterbore_depth": 7.0,
        "front_large_hole_center_offset_z": 59.0,
        "front_large_holes": [],
        "side_hole_count_per_side": 2,
        "side_hole_radius": 4.2,
        "side_hole_center_y": -10.0,
        "side_hole_z_offsets": [42.0, 80.0],
        "side_hole_sides": ["left", "right"],
        "bottom_cross_slots_enabled": True,
        "bottom_long_rail_count": 2,
        "bottom_long_rail_y_offsets": [-30.0, 30.0],
        "top_plate_rows": 2,
        "top_plate_cols": 2,
        "top_plate_height": 9.0,
        "top_plate_margin_x": 18.0,
        "top_plate_margin_y": 12.0,
        "top_plate_gap_x": 8.0,
        "top_plate_gap_y": 7.0,
        "top_plate_screw_rows": 2,
        "top_plate_screw_cols": 2,
        "top_plate_screw_radius": 2.6,
        "top_plate_screw_ring_outer_radius": 5.4,
        "top_plate_screw_ring_inner_radius": 2.6,
        "top_plate_groove_enabled": True,
        "bottom_panel_rows": 2,
        "bottom_panel_cols": 2,
        "bottom_panel_length": 84.0,
        "bottom_panel_depth": 33.0,
        "bottom_panel_gap_x": 24.0,
        "bottom_panel_gap_y": 15.0,
        "core_enabled": True,
        "core_scale": 1.0,
        "core_axis_z": 18.0,
        "core_axis_y": 0.0,
        "core_origin_x": 0.0,
        "left_core_enabled": True,
        "right_core_enabled": True,
        "spline_rib_count": 8,
        "guide_lines_enabled": True,
    }


def build_script(
    *,
    doc_name: str,
    name_prefix: str,
    clear_document: bool,
    screenshot_path: str,
    fcstd_path: str,
    model_params: dict[str, Any],
) -> str:
    return f"""
import math
import os
import json
import FreeCAD as App
import Part

try:
    import FreeCADGui as Gui
except Exception:
    Gui = None

doc_name = {py_str(doc_name)}
prefix = {py_str(name_prefix)}
clear_document = {bool(clear_document)!r}
screenshot_path = {py_str(screenshot_path)}
fcstd_path = {py_str(fcstd_path)}
P = json.loads({py_str(json.dumps(model_params, ensure_ascii=False))})

doc = App.getDocument(doc_name) if doc_name in App.listDocuments() else None
if doc is None:
    doc = App.newDocument(doc_name)
App.setActiveDocument(doc.Name)

if clear_document:
    for obj in list(doc.Objects):
        doc.removeObject(obj.Name)
else:
    for obj in list(doc.Objects):
        if obj.Name.startswith(prefix + "_") or obj.Label.startswith(prefix + "_"):
            doc.removeObject(obj.Name)

group = doc.addObject("App::DocumentObjectGroup", prefix + "_Group")

orange = (1.0, 0.58, 0.02)
orange_side = (0.82, 0.43, 0.00)
orange_dark = (0.58, 0.28, 0.00)
yellow = (1.0, 0.70, 0.06)
steel = (0.72, 0.78, 0.80)
dark_steel = (0.16, 0.18, 0.18)
black = (0.02, 0.02, 0.02)
white = (0.92, 0.94, 0.90)
red = (0.85, 0.04, 0.02)
cyan = (0.00, 0.80, 0.95)


def add_obj(name, shape, color, transparency=0, display_mode=None):
    obj = doc.addObject("Part::Feature", prefix + "_" + name)
    obj.Shape = shape
    obj.Label = prefix + "_" + name
    group.addObject(obj)
    try:
        obj.ViewObject.ShapeColor = color
        obj.ViewObject.Transparency = transparency
        if display_mode:
            obj.ViewObject.DisplayMode = display_mode
    except Exception:
        pass
    return obj


def box_shape(length, depth, height, cx, cy, bottom_z):
    shape = Part.makeBox(length, depth, height)
    shape.translate(App.Vector(cx - length / 2.0, cy - depth / 2.0, bottom_z))
    return shape


def cyl_shape(radius, height, base, axis):
    return Part.makeCylinder(radius, height, App.Vector(*base), App.Vector(*axis))


def cone_shape(r1, r2, length, base, axis):
    return Part.makeCone(r1, r2, length, App.Vector(*base), App.Vector(*axis))


def cut_box(shape, length, depth, height, cx, cy, bottom_z):
    return shape.cut(box_shape(length, depth, height, cx, cy, bottom_z))


def cut_cylinder(shape, radius, height, base, axis):
    return shape.cut(cyl_shape(radius, height, base, axis))


def add_torus(name, outer_radius, inner_radius, center, axis, color):
    major = (outer_radius + inner_radius) / 2.0
    minor = max(0.05, (outer_radius - inner_radius) / 2.0)
    shape = Part.makeTorus(major, minor, App.Vector(*center), App.Vector(*axis))
    return add_obj(name, shape, color)


def add_face_ring_y(name, x, z, outer_radius=8.2, inner_radius=4.4, y=-48.8):
    return add_torus(name, outer_radius, inner_radius, (x, y, z), (0, -1, 0), steel)


def add_side_ring_x(name, x, y, z, outer_radius=8.0, inner_radius=4.0):
    axis = (1, 0, 0) if x > 0 else (-1, 0, 0)
    return add_torus(name, outer_radius, inner_radius, (x, y, z), axis, steel)


def add_top_ring(name, x, y, z, outer_radius=5.4, inner_radius=2.6):
    return add_torus(name, outer_radius, inner_radius, (x, y, z), (0, 0, 1), steel)


def add_line_box(name, length, depth, height, cx, cy, bottom_z, color=white):
    return add_obj(name, box_shape(length, depth, height, cx, cy, bottom_z), color)


# Coordinate frame: X = mold length, Y = depth, Z = height.
L = float(P["block_length"])
D = float(P["block_depth"])
H = float(P["block_height"])
bottom_z = float(P["block_bottom_z"])
top_z = bottom_z + H
front_y = -D / 2.0
back_y = D / 2.0

block = box_shape(L, D, H, 0, 0, bottom_z)

# Main front rectangular pocket/window and a smaller side slot.
if P.get("front_window_enabled", True):
    block = cut_box(
        block,
        float(P["front_window_width"]),
        float(P["front_window_depth"]),
        float(P["front_window_height"]),
        float(P["front_window_x"]),
        front_y + 30.0,
        bottom_z + float(P["front_window_bottom_offset"]),
    )
if P.get("right_slot_enabled", True):
    block = cut_box(
        block,
        float(P["right_slot_width"]),
        float(P["right_slot_depth"]),
        float(P["right_slot_height"]),
        float(P["right_slot_x"]),
        front_y + 10.0,
        bottom_z + float(P["right_slot_bottom_offset"]),
    )
if P.get("bottom_center_notch_enabled", True):
    block = cut_box(block, 22.0, 28.0, 16.0, 0.0, front_y + 12.0, bottom_z - 1.0)

# Top center and end notches/grooves visible in the reference.
if P.get("top_center_notch_enabled", True):
    block = cut_box(block, 14.0, 14.0, 10.0, 0.0, front_y + 7.0, top_z - 5.0)
end_notch_count = int(P.get("top_end_notch_count", 2))
if end_notch_count > 0:
    if end_notch_count == 1:
        notch_xs = [0.0]
    else:
        usable = L * 0.86
        notch_xs = [-usable / 2.0 + i * usable / (end_notch_count - 1) for i in range(end_notch_count)]
    for sx in notch_xs:
        block = cut_box(block, 11.0, 13.0, 9.0, sx, front_y + 6.0, top_z - 4.0)

# Through and counterbored front holes.
small_count = max(0, int(P.get("front_small_hole_count", 7)))
small_rows = max(0, int(P.get("front_small_hole_rows", 2)))
small_pitch = float(P.get("front_small_hole_pitch", 19.0))
small_row_pitch = float(P.get("front_small_hole_row_pitch", 35.0))
small_center_x = float(P.get("front_small_hole_center_x", 0.0))
small_center_z = bottom_z + float(P.get("front_small_hole_center_offset_z", 60.5))
small_xs = [
    small_center_x - (small_count - 1) * small_pitch / 2.0 + i * small_pitch
    for i in range(small_count)
]
small_zs = [
    small_center_z - (small_rows - 1) * small_row_pitch / 2.0 + i * small_row_pitch
    for i in range(small_rows)
]
for z in small_zs:
    for x in small_xs:
        if P.get("front_small_hole_skip_window", True) and -88 < x < -48 and bottom_z + 34.0 < z < bottom_z + 92.0:
            continue
        block = cut_cylinder(block, float(P["front_small_hole_radius"]), D + 8.0, (x, front_y - 4.0, z), (0, 1, 0))

large_front_holes = []
raw_large_holes = P.get("front_large_holes") or []
if raw_large_holes:
    for item in raw_large_holes:
        if isinstance(item, dict):
            hx = float(item.get("x", 0.0))
            hz = float(item.get("z", item.get("z_offset", float(P["front_large_hole_center_offset_z"]))))
        else:
            hx = float(item[0])
            hz = float(item[1])
        if abs(hz) < H + 40.0:
            hz = bottom_z + hz
        large_front_holes.append((hx, hz))
else:
    large_count = max(0, int(P.get("front_large_hole_count", 7)))
    if large_count == 7:
        large_front_holes = [
            (-L * 0.436, bottom_z + 24), (-L * 0.436, bottom_z + 94),
            (-L * 0.164, bottom_z + 58), (L * 0.164, bottom_z + 24), (L * 0.164, bottom_z + 94),
            (L * 0.418, bottom_z + 24), (L * 0.418, bottom_z + 94),
        ]
    elif large_count > 0:
        span = L * 0.82
        z_large = bottom_z + float(P.get("front_large_hole_center_offset_z", 59.0))
        large_front_holes = [
            (-span / 2.0 + i * span / max(large_count - 1, 1), z_large)
            for i in range(large_count)
        ]
for x, z in large_front_holes:
    block = cut_cylinder(block, float(P["front_large_hole_radius"]), D + 8.0, (x, front_y - 4.0, z), (0, 1, 0))
    block = cut_cylinder(block, float(P["front_large_counterbore_radius"]), float(P["front_large_counterbore_depth"]), (x, front_y - 4.5, z), (0, 1, 0))

# Side mounting holes.
side_xs = []
for side in P.get("side_hole_sides", ["left", "right"]):
    if str(side).lower() == "left":
        side_xs.append(-L / 2.0)
    elif str(side).lower() == "right":
        side_xs.append(L / 2.0)
side_z_offsets = P.get("side_hole_z_offsets") or []
if not side_z_offsets:
    count = max(0, int(P.get("side_hole_count_per_side", 2)))
    side_z_offsets = [
        42.0 + i * (38.0 / max(count - 1, 1))
        for i in range(count)
    ]
for sx in side_xs:
    for z_offset in side_z_offsets[: max(0, int(P.get("side_hole_count_per_side", len(side_z_offsets))))]:
        z = bottom_z + float(z_offset)
        block = cut_cylinder(
            block,
            float(P["side_hole_radius"]),
            D + 10.0,
            (sx - 1.0 if sx > 0 else sx + 1.0, float(P["side_hole_center_y"]), z),
            ((1 if sx < 0 else -1), 0, 0),
        )

# Bottom cross channels and sliding rail recesses.
if P.get("bottom_cross_slots_enabled", True):
    block = cut_box(block, L + 2.0, 8.0, 8.0, 0.0, 0.0, bottom_z - 1.0)
    block = cut_box(block, 8.0, D + 2.0, 8.0, 0.0, 0.0, bottom_z - 1.0)
rail_offsets = P.get("bottom_long_rail_y_offsets") or []
if not rail_offsets:
    rail_count = max(0, int(P.get("bottom_long_rail_count", 2)))
    rail_offsets = [-(rail_count - 1) * 30.0 / 2.0 + i * 30.0 for i in range(rail_count)]
for cy in rail_offsets:
    block = cut_box(block, L * 0.82, 4.0, 5.0, 0.0, float(cy), bottom_z - 0.8)

try:
    block = block.removeSplitter()
except Exception:
    pass
add_obj("Main_Block_Cut_With_Holes_Window_Grooves", block, orange)

# Front seam and block split lines.
add_line_box("Front_Horizontal_Split_Line", L + 1.0, 1.2, 1.2, 0.0, front_y - 0.7, bottom_z + H / 2.0, white)
add_line_box("Left_Side_Split_Line", 1.2, D + 0.6, 1.2, -L / 2.0 - 0.7, 0.0, bottom_z + H / 2.0, white)
add_line_box("Right_Side_Split_Line", 1.2, D + 0.6, 1.2, L / 2.0 + 0.7, 0.0, bottom_z + H / 2.0, white)

# Rectangular pocket details.
add_line_box("Window_Back_Wall", 35.0, 1.6, 46.0, -70.0, front_y + 66.0, bottom_z + 38.0, orange_dark)
add_line_box("Window_Diagonal_Rib_A", 2.0, 2.0, 56.0, -78.0, front_y - 1.2, bottom_z + 33.0, steel)
diag = doc.getObject(prefix + "_Window_Diagonal_Rib_A")
if diag:
    diag.Placement.Rotation = App.Rotation(App.Vector(0, 1, 0), -34)
add_line_box("Window_Diagonal_Rib_B", 2.0, 2.0, 50.0, -61.0, front_y - 1.0, bottom_z + 38.0, steel)
diag = doc.getObject(prefix + "_Window_Diagonal_Rib_B")
if diag:
    diag.Placement.Rotation = App.Rotation(App.Vector(0, 1, 0), 32)

# Rings and dark liners for front holes.
for idx, (x, z) in enumerate(large_front_holes, start=1):
    add_face_ring_y("Front_Large_Counterbore_Ring_" + str(idx), x, z)
for z in (bottom_z + 43.0, bottom_z + 78.0):
    for idx, x in enumerate(small_xs, start=1):
        if -88 < x < -48 and bottom_z + 34.0 < z < bottom_z + 92.0:
            continue
        liner = add_face_ring_y("Front_Small_Hole_Dark_Liner_" + str(idx) + "_" + str(int(z)), x, z, 3.5, 2.8, front_y - 0.4)
        try:
            liner.ViewObject.ShapeColor = dark_steel
        except Exception:
            pass

for sx in side_xs:
    ring_x = sx - 0.8 if sx < 0 else sx + 0.8
    for idx, z_offset in enumerate(side_z_offsets[: max(0, int(P.get("side_hole_count_per_side", len(side_z_offsets))))], start=1):
        z = bottom_z + float(z_offset)
        add_side_ring_x(("Left" if sx < 0 else "Right") + "_Side_Ring_" + str(idx), ring_x, float(P["side_hole_center_y"]), z)

# Top attached plates and top grooves.
pad_cols = max(1, int(P.get("top_plate_cols", 2)))
pad_rows = max(1, int(P.get("top_plate_rows", 2)))
pad_gap_x = float(P.get("top_plate_gap_x", 8.0))
pad_gap_y = float(P.get("top_plate_gap_y", 7.0))
pad_h = float(P.get("top_plate_height", 9.0))
pad_l = (L - 2 * float(P.get("top_plate_margin_x", 18.0)) - pad_gap_x * (pad_cols - 1)) / pad_cols
pad_d = (D - 2 * float(P.get("top_plate_margin_y", 12.0)) - pad_gap_y * (pad_rows - 1)) / pad_rows
pad_centers = []
for row in range(pad_rows):
    cy = -((pad_rows - 1) * (pad_d + pad_gap_y)) / 2.0 + row * (pad_d + pad_gap_y)
    for col in range(pad_cols):
        cx = -((pad_cols - 1) * (pad_l + pad_gap_x)) / 2.0 + col * (pad_l + pad_gap_x)
        pad_centers.append((cx, cy))
for idx, (cx, cy) in enumerate(pad_centers, start=1):
    shape = box_shape(pad_l, pad_d, pad_h, cx, cy, top_z)
    screw_cols = max(0, int(P.get("top_plate_screw_cols", 2)))
    screw_rows = max(0, int(P.get("top_plate_screw_rows", 2)))
    screw_points = []
    for scol in range(screw_cols):
        hx = 0.0 if screw_cols == 1 else -pad_l * 0.36 + scol * (pad_l * 0.72 / (screw_cols - 1))
        for srow in range(screw_rows):
            hy = 0.0 if screw_rows == 1 else -pad_d * 0.28 + srow * (pad_d * 0.56 / (screw_rows - 1))
            screw_points.append((hx, hy))
    for hx, hy in screw_points:
        shape = shape.cut(cyl_shape(float(P["top_plate_screw_radius"]), pad_h + 4.0, (cx + hx, cy + hy, top_z - 1.0), (0, 0, 1)))
    obj = add_obj("Top_Attached_Plate_" + str(idx), shape, yellow)
    if P.get("top_plate_groove_enabled", True):
        add_line_box("Top_Plate_Long_Groove_" + str(idx), pad_l * 0.72, 2.0, 1.3, cx, cy, top_z + pad_h + 0.15, orange_dark)
    for hx, hy in screw_points:
        add_torus(
            "Top_Plate_Screw_Ring_" + str(idx) + "_" + str(int(hx)) + "_" + str(int(hy)),
            float(P["top_plate_screw_ring_outer_radius"]),
            float(P["top_plate_screw_ring_inner_radius"]),
            (cx + hx, cy + hy, top_z + pad_h + 0.35),
            (0, 0, 1),
            steel,
        )

add_line_box("Top_Cross_Channel_X", L - 20.0, 4.0, 2.2, 0.0, 0.0, top_z + 1.0, orange_dark)
add_line_box("Top_Cross_Channel_Y", 4.0, D - 20.0, 2.2, 0.0, 0.0, top_z + 1.0, orange_dark)

# Bottom face visible rails/panels and center lines.
bottom_cols = max(1, int(P.get("bottom_panel_cols", 2)))
bottom_rows = max(1, int(P.get("bottom_panel_rows", 2)))
panel_l = float(P.get("bottom_panel_length", 84.0))
panel_d = float(P.get("bottom_panel_depth", 33.0))
panel_gap_x = float(P.get("bottom_panel_gap_x", 24.0))
panel_gap_y = float(P.get("bottom_panel_gap_y", 15.0))
for col in range(bottom_cols):
    sx = -((bottom_cols - 1) * (panel_l + panel_gap_x)) / 2.0 + col * (panel_l + panel_gap_x)
    for row in range(bottom_rows):
        sy = -((bottom_rows - 1) * (panel_d + panel_gap_y)) / 2.0 + row * (panel_d + panel_gap_y)
        add_line_box("Bottom_Panel_" + str(int(sx)) + "_" + str(int(sy)), panel_l, panel_d, 2.0, sx, sy, bottom_z - 3.0, orange_side)
        add_line_box("Bottom_Red_Centerline_" + str(int(sx)) + "_" + str(int(sy)), panel_l * 0.76, 1.0, 0.8, sx, sy, bottom_z - 4.4, red)
for cy in rail_offsets:
    add_line_box("Bottom_Silver_Rail_" + str(int(cy)), L * 0.84, 2.2, 2.2, 0.0, float(cy) - 2.0, bottom_z - 5.8, steel)
add_line_box("Bottom_Center_Cross_Rail_X", L * 0.80, 2.6, 2.6, 0.0, 0.0, bottom_z - 6.2, steel)
add_line_box("Bottom_Center_Cross_Rail_Y", 2.6, D * 0.78, 2.6, 0.0, 0.0, bottom_z - 6.2, steel)

# Core/insert assembly under the mold, aligned on one X-axis.
shaft_z = float(P.get("core_axis_z", 18.0))
shaft_y = float(P.get("core_axis_y", 0.0))
core_scale = float(P.get("core_scale", 1.0))
core_origin_x = float(P.get("core_origin_x", 0.0))


def sx(value):
    return core_origin_x + float(value) * core_scale


def sr(value):
    return float(value) * core_scale


def add_x_cyl(name, radius, x0, x1, color=orange):
    return add_obj(name, cyl_shape(sr(radius), sx(x1) - sx(x0), (sx(x0), shaft_y, shaft_z), (1, 0, 0)), color)


def add_x_cone(name, r1, r2, x0, x1, color=orange):
    return add_obj(name, cone_shape(sr(r1), sr(r2), sx(x1) - sx(x0), (sx(x0), shaft_y, shaft_z), (1, 0, 0)), color)


def add_x_band(name, radius, x, width=3.0, color=orange_side):
    return add_x_cyl(name, radius, x - width / 2.0, x + width / 2.0, color)


if P.get("core_enabled", True):
    if P.get("left_core_enabled", True):
        add_x_cone("Core_Left_Tapered_Tip", 4.5, 9.0, -125.0, -90.0)
        add_x_cyl("Core_Left_Main_Shaft", 9.0, -90.0, -53.0)
        add_x_band("Core_Left_Rear_Collar", 12.0, -82.0, 4.0)
        add_x_band("Core_Left_Front_Collar", 12.5, -52.0, 5.0)
        add_x_cyl("Core_Left_Splined_Base", 7.0, -52.0, -18.0, yellow)
        rib_count = max(0, int(P.get("spline_rib_count", 8)))
        for idx in range(1, rib_count + 1):
            angle = (idx - 1) * 360.0 / max(rib_count, 1)
            rad = math.radians(angle)
            ry = math.cos(rad) * sr(7.2)
            rz = math.sin(rad) * sr(7.2)
            rib = box_shape(sr(30.0), sr(2.0), sr(2.0), sx(-35.0), shaft_y + ry, shaft_z + rz - sr(1.0))
            rib.rotate(App.Vector(sx(-35.0), shaft_y, shaft_z), App.Vector(1, 0, 0), angle)
            add_obj("Core_Left_Spline_Rib_" + str(idx), rib, orange_dark)
        add_x_cyl("Core_Left_Nose_Pin", 3.0, -132.0, -125.0, steel)

    if P.get("right_core_enabled", True):
        add_x_cyl("Core_Right_Pin", 5.0, 4.0, 14.0, steel)
        add_x_cyl("Core_Right_Entry_Neck", 8.0, 14.0, 28.0)
        add_x_band("Core_Right_Entry_Collar", 14.0, 27.0, 6.0)
        add_x_cyl("Core_Right_Big_Section", 15.0, 30.0, 70.0)
        add_x_band("Core_Right_Left_Band", 17.5, 42.0, 5.0)
        add_x_band("Core_Right_Right_Band", 17.5, 69.0, 5.0)
        add_x_cyl("Core_Right_Long_Shaft", 11.0, 70.0, 118.0)
        add_x_band("Core_Right_End_Collar", 14.0, 103.0, 5.0)
        add_x_cone("Core_Right_Tapered_Tip", 11.0, 6.0, 118.0, 142.0)
        add_x_cyl("Core_Right_End_Pin", 3.0, 142.0, 149.0, steel)
    add_x_cyl("Core_Red_Axis_Line", 0.7, -136.0, 153.0, red)

# A few visual guide axes, matching the source reference feel.
if P.get("guide_lines_enabled", True):
    add_obj("Left_Cyan_Guide_Line", cyl_shape(0.7, 90.0, (-L / 2.0 - 4.0, front_y - 4.0, bottom_z - 6.0), (0, 0, 1)), cyan)
    add_obj("Right_Cyan_Guide_Line", cyl_shape(0.7, 88.0, (L / 2.0 + 2.0, front_y - 4.0, bottom_z - 4.0), (0, 0, 1)), cyan)

doc.recompute()

try:
    if Gui is not None:
        Gui.ActiveDocument = Gui.getDocument(doc.Name)
        view = Gui.ActiveDocument.ActiveView
        view.viewIsometric()
        view.fitAll()
        if screenshot_path:
            parent = os.path.dirname(screenshot_path)
            if parent and not os.path.exists(parent):
                os.makedirs(parent)
            view.saveImage(screenshot_path, 1400, 1000, "Black")
except Exception:
    pass

if fcstd_path:
    try:
        parent = os.path.dirname(fcstd_path)
        if parent and not os.path.exists(parent):
            os.makedirs(parent)
        doc.saveAs(fcstd_path)
    except Exception:
        pass

print("Success: built approximate J26003 with " + str(len(doc.Objects)) + " objects")
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Build an approximate complete J26003 model in FreeCAD.")
    parser.add_argument("--doc-name", "--doc_name", dest="doc_name", default="J26003_Approximate_Rebuild")
    parser.add_argument("--name-prefix", "--name_prefix", dest="name_prefix", default="J26003Approx")
    parser.add_argument("--clear-document", "--clear_document", dest="clear_document", default="true")
    parser.add_argument("--screenshot-path", "--screenshot_path", dest="screenshot_path", default="")
    parser.add_argument("--fcstd-path", "--fcstd_path", dest="fcstd_path", default="")
    parser.add_argument("--extra-params-json", "--extra_params_json", dest="extra_params_json", default="")

    for key in (
        "block_length",
        "block_depth",
        "block_height",
        "block_bottom_z",
        "front_window_x",
        "front_window_width",
        "front_window_depth",
        "front_window_height",
        "front_window_bottom_offset",
        "right_slot_x",
        "right_slot_width",
        "right_slot_depth",
        "right_slot_height",
        "right_slot_bottom_offset",
        "front_small_hole_radius",
        "front_small_hole_pitch",
        "front_small_hole_row_pitch",
        "front_small_hole_center_x",
        "front_small_hole_center_offset_z",
        "front_large_hole_radius",
        "front_large_counterbore_radius",
        "front_large_counterbore_depth",
        "front_large_hole_center_offset_z",
        "side_hole_radius",
        "side_hole_center_y",
        "top_plate_height",
        "top_plate_margin_x",
        "top_plate_margin_y",
        "top_plate_gap_x",
        "top_plate_gap_y",
        "top_plate_screw_radius",
        "top_plate_screw_ring_outer_radius",
        "top_plate_screw_ring_inner_radius",
        "bottom_panel_length",
        "bottom_panel_depth",
        "bottom_panel_gap_x",
        "bottom_panel_gap_y",
        "core_scale",
        "core_axis_z",
        "core_axis_y",
        "core_origin_x",
    ):
        parser.add_argument("--" + key.replace("_", "-"), "--" + key, dest=key, type=float, default=None)

    for key in (
        "top_end_notch_count",
        "front_small_hole_count",
        "front_small_hole_rows",
        "front_large_hole_count",
        "side_hole_count_per_side",
        "bottom_long_rail_count",
        "top_plate_rows",
        "top_plate_cols",
        "top_plate_screw_rows",
        "top_plate_screw_cols",
        "bottom_panel_rows",
        "bottom_panel_cols",
        "spline_rib_count",
    ):
        parser.add_argument("--" + key.replace("_", "-"), "--" + key, dest=key, type=int, default=None)

    for key in (
        "front_window_enabled",
        "right_slot_enabled",
        "bottom_center_notch_enabled",
        "top_center_notch_enabled",
        "front_small_hole_skip_window",
        "bottom_cross_slots_enabled",
        "top_plate_groove_enabled",
        "core_enabled",
        "left_core_enabled",
        "right_core_enabled",
        "guide_lines_enabled",
    ):
        parser.add_argument("--" + key.replace("_", "-"), "--" + key, dest=key, default=None)

    parser.add_argument("--front-large-holes-json", "--front_large_holes_json", dest="front_large_holes_json", default="")
    parser.add_argument("--side-hole-z-offsets", "--side_hole_z_offsets", dest="side_hole_z_offsets", default="")
    parser.add_argument("--bottom-long-rail-y-offsets", "--bottom_long_rail_y_offsets", dest="bottom_long_rail_y_offsets", default="")
    parser.add_argument("--side-hole-sides-json", "--side_hole_sides_json", dest="side_hole_sides_json", default="")
    args = parser.parse_args()

    model_params = default_model_params()
    for key in list(model_params):
        if hasattr(args, key):
            value = getattr(args, key)
            if value is not None:
                if isinstance(model_params[key], bool):
                    model_params[key] = str_to_bool(value)
                else:
                    model_params[key] = value

    if args.front_large_holes_json:
        model_params["front_large_holes"] = parse_json_value(args.front_large_holes_json, [])
    if args.side_hole_z_offsets:
        model_params["side_hole_z_offsets"] = parse_number_list(args.side_hole_z_offsets, model_params["side_hole_z_offsets"])
    if args.bottom_long_rail_y_offsets:
        model_params["bottom_long_rail_y_offsets"] = parse_number_list(args.bottom_long_rail_y_offsets, model_params["bottom_long_rail_y_offsets"])
    if args.side_hole_sides_json:
        model_params["side_hole_sides"] = parse_json_value(args.side_hole_sides_json, model_params["side_hole_sides"])
    extra_params = parse_json_value(args.extra_params_json, {})
    if isinstance(extra_params, dict):
        model_params.update(extra_params)

    result = send_to_freecad(
        build_script(
            doc_name=args.doc_name,
            name_prefix=args.name_prefix,
            clear_document=str_to_bool(args.clear_document),
            screenshot_path=args.screenshot_path,
            fcstd_path=args.fcstd_path,
            model_params=model_params,
        )
    )
    if "Success" in result or result.strip() == "":
        print(f"Built approximate J26003 in FreeCAD document {args.doc_name!r}.")
        if args.screenshot_path:
            path = Path(args.screenshot_path).resolve()
            print(f"Screenshot requested at: {path}")
        if args.fcstd_path:
            path = Path(args.fcstd_path).resolve()
            print(f"FreeCAD document requested at: {path}")
        return 0
    print(result.strip(), file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
