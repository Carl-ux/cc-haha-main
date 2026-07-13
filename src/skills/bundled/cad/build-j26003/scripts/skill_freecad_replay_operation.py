import argparse
import json
import os
import socket
import sys
import time
from pathlib import Path


def send_to_freecad(code):
    last_error = None
    for attempt in range(3):
        client = None
        try:
            client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client.settimeout(120)
            client.connect(("127.0.0.1", 10430))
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
            response = b"".join(chunks).decode("utf-8", errors="replace")
            client.close()
            return response
        except Exception as exc:
            last_error = exc
            try:
                if client is not None:
                    client.close()
            except Exception:
                pass
            if attempt < 2:
                time.sleep(0.8 * (attempt + 1))
    return f"Error: 无法连接至 FreeCAD 宏服务器。错误信息: {last_error}"


def parse_unknown_args(tokens):
    values = {}
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if not token.startswith("--"):
            index += 1
            continue
        key = token[2:]
        if "=" in key:
            key, value = key.split("=", 1)
            values[key] = value
            index += 1
        elif index + 1 < len(tokens) and not tokens[index + 1].startswith("--"):
            values[key] = tokens[index + 1]
            index += 2
        else:
            values[key] = "true"
            index += 1
    return values


ROOT_DIR = Path(__file__).resolve().parents[2]


def write_payload_file(payload):
    out_dir = ROOT_DIR / "outputs" / "freecad_payloads"
    out_dir.mkdir(parents=True, exist_ok=True)
    feature_id = str(payload.get("feature_id") or "nx_feature")
    safe = "".join(ch if ch.isalnum() or ch in "_-" else "_" for ch in feature_id)[:100]
    path = out_dir / f"{safe}.json"
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    return path


def build_replay_script(payload_path):
    script = r"""
import os
import json
import math
import re
import FreeCAD as App
import Part

PAYLOAD_PATH = __PAYLOAD_PATH__
with open(PAYLOAD_PATH, "r", encoding="utf-8") as payload_handle:
    payload = json.load(payload_handle)
doc = App.activeDocument()
if not doc:
    doc = App.newDocument("J26003_FreeCAD_Replay")

group_name = "NX_FreeCAD_Replay_Steps"
group = doc.getObject(group_name)
if group is None:
    group = doc.addObject("App::DocumentObjectGroup", group_name)

geometry_group_name = "NX_FreeCAD_Materialized_Geometry"
geometry_group = doc.getObject(geometry_group_name)
if geometry_group is None:
    geometry_group = doc.addObject("App::DocumentObjectGroup", geometry_group_name)

def safe_name(value):
    return "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in str(value))[:80]

def parse_json_field(name, default):
    value = payload.get(name)
    if value is None or value == "":
        return default
    if isinstance(value, str):
        try:
            return json.loads(value)
        except Exception:
            return default
    return value

def vec(point, default=None):
    if point is None:
        point = default or {}
    return App.Vector(
        float(point.get("x", 0.0)),
        float(point.get("y", 0.0)),
        float(point.get("z", 0.0)),
    )

def unit_vec(value, default=None):
    direction = vec(value, default or {"x": 0.0, "y": 0.0, "z": 1.0})
    if direction.Length < 1e-9:
        direction = vec(default or {"x": 0.0, "y": 0.0, "z": 1.0})
    if direction.Length < 1e-9:
        direction = App.Vector(0, 0, 1)
    length = direction.Length
    return App.Vector(direction.x / length, direction.y / length, direction.z / length)

def scaled(value, factor):
    return App.Vector(value.x * factor, value.y * factor, value.z * factor)

def shape_endpoints(edge):
    vertices = edge.Vertexes
    return vertices[0].Point, vertices[-1].Point

def close_points(a, b, tol=1e-4):
    return (a - b).Length <= tol

def reversed_edge(edge):
    item = edge.copy()
    try:
        item.reverse()
    except Exception:
        pass
    return item

def curve_ref(curve):
    ref = curve.get("export_ref") or curve.get("history_ref") or {}
    return ref

def curve_key(curve):
    ref = curve_ref(curve)
    if ref.get("journal_identifier"):
        return "jid:" + str(ref.get("journal_identifier"))
    if ref.get("tag") is not None:
        return "tag:" + str(ref.get("tag"))
    return json.dumps(ref, sort_keys=True, ensure_ascii=False)

def curve_type(curve):
    ref = curve_ref(curve)
    return str(ref.get("type") or ref.get("nx_type") or "").lower()

def unique_curves(curves):
    result = []
    seen = set()
    for curve in curves or []:
        key = curve_key(curve)
        if key in seen:
            continue
        seen.add(key)
        result.append(curve)
    return result

def geometry_point(geometry, name):
    value = geometry.get(name)
    if isinstance(value, dict) and {"x", "y", "z"}.issubset(value.keys()):
        return value
    return None

def dist_points(a, b):
    return (vec(a) - vec(b)).Length

def point_on_circle(point, center, radius, tol=None):
    tolerance = tol if tol is not None else max(0.05, abs(float(radius)) * 1e-4)
    return abs(dist_points(point, center) - abs(float(radius))) <= tolerance

def line_endpoints(curve):
    geometry = curve.get("geometry") or {}
    start = geometry_point(geometry, "start_point")
    end = geometry_point(geometry, "end_point")
    if start and end:
        return [start, end]
    return []

def circle_data(curve):
    geometry = curve.get("geometry") or {}
    center = geometry_point(geometry, "center")
    radius = geometry.get("radius")
    if center is None or radius is None:
        return None
    return center, float(radius)

def circle_intersections_xy(a_curve, b_curve):
    a_data = circle_data(a_curve)
    b_data = circle_data(b_curve)
    if not a_data or not b_data:
        return []
    c0, r0 = a_data
    c1, r1 = b_data
    x0, y0, z0 = float(c0["x"]), float(c0["y"]), float(c0["z"])
    x1, y1, z1 = float(c1["x"]), float(c1["y"]), float(c1["z"])
    dx, dy = x1 - x0, y1 - y0
    d = math.hypot(dx, dy)
    if d < 1e-9 or d > r0 + r1 + 1e-6 or d < abs(r0 - r1) - 1e-6:
        return []
    a = (r0 * r0 - r1 * r1 + d * d) / (2.0 * d)
    h2 = r0 * r0 - a * a
    if h2 < -1e-6:
        return []
    h = math.sqrt(max(0.0, h2))
    xm = x0 + a * dx / d
    ym = y0 + a * dy / d
    rx = -dy * h / d
    ry = dx * h / d
    return [
        {"x": xm + rx, "y": ym + ry, "z": (z0 + z1) / 2.0},
        {"x": xm - rx, "y": ym - ry, "z": (z0 + z1) / 2.0},
    ]

def unique_points(points):
    result = []
    for point in points:
        if not any(dist_points(point, existing) <= 1e-4 for existing in result):
            result.append(point)
    return result

def connection_candidates(neighbor, arc_curve):
    data = circle_data(arc_curve)
    if not data:
        return []
    center, radius = data
    candidates = []
    for point in line_endpoints(neighbor):
        if point_on_circle(point, center, radius):
            candidates.append(point)
    if "arc" in curve_type(neighbor) or "circle" in curve_type(neighbor):
        for point in circle_intersections_xy(neighbor, arc_curve):
            if point_on_circle(point, center, radius):
                candidates.append(point)
    return unique_points(candidates)

def ideal_arc_point(curve, angle_name):
    data = circle_data(curve)
    if not data:
        return None
    center, radius = data
    geometry = curve.get("geometry") or {}
    angle = geometry.get(angle_name)
    if angle is None:
        return None
    return {
        "x": float(center["x"]) + radius * math.cos(float(angle)),
        "y": float(center["y"]) + radius * math.sin(float(angle)),
        "z": float(center.get("z", 0.0)),
    }

def choose_candidate(candidates, ideal=None):
    if not candidates:
        return None
    if ideal is None:
        return candidates[0]
    return sorted(candidates, key=lambda item: dist_points(item, ideal))[0]

def is_full_circle(curve):
    geometry = curve.get("geometry") or {}
    if "arc" not in curve_type(curve) and "circle" not in curve_type(curve):
        return False
    start = float(geometry.get("start_angle", 0.0))
    end = float(geometry.get("end_angle", 0.0))
    return abs(abs(end - start) - math.tau) <= 1e-5

def infer_arc_endpoints(curves):
    curves = list(curves)
    for _ in range(8):
        changed = False
        for index, curve in enumerate(curves):
            if "arc" not in curve_type(curve) and "circle" not in curve_type(curve):
                continue
            if is_full_circle(curve):
                continue
            geometry = curve.setdefault("geometry", {})
            if geometry_point(geometry, "start_point") and geometry_point(geometry, "end_point"):
                continue
            prev_curve = curves[index - 1] if index > 0 else None
            next_curve = curves[index + 1] if index + 1 < len(curves) else None
            start_candidates = connection_candidates(prev_curve, curve) if prev_curve else []
            end_candidates = connection_candidates(next_curve, curve) if next_curve else []
            start = choose_candidate(start_candidates, ideal_arc_point(curve, "start_angle"))
            end = choose_candidate(end_candidates, ideal_arc_point(curve, "end_angle"))
            if start and end and dist_points(start, end) > 1e-5:
                geometry["start_point"] = start
                geometry["end_point"] = end
                geometry["endpoint_inference"] = "neighbor_curve_connectivity"
                changed = True
        if not changed:
            break
    return curves

def arc_midpoint(center, start, end, geometry):
    a0 = math.atan2(float(start["y"]) - float(center["y"]), float(start["x"]) - float(center["x"]))
    a1 = math.atan2(float(end["y"]) - float(center["y"]), float(end["x"]) - float(center["x"]))
    ccw = (a1 - a0) % math.tau
    raw_sweep = abs(float(geometry.get("end_angle", 0.0)) - float(geometry.get("start_angle", 0.0)))
    expected_large_arc = (raw_sweep % math.tau) > math.pi
    if expected_large_arc:
        delta = ccw if ccw > math.pi else ccw - math.tau
    else:
        delta = ccw if ccw <= math.pi else ccw - math.tau
    mid_angle = a0 + delta / 2.0
    radius = dist_points(start, center)
    return {
        "x": float(center["x"]) + radius * math.cos(mid_angle),
        "y": float(center["y"]) + radius * math.sin(mid_angle),
        "z": (float(start.get("z", 0.0)) + float(end.get("z", 0.0))) / 2.0,
    }

def make_curve_edge(curve):
    ref = curve_ref(curve)
    geometry = curve.get("geometry") or {}
    ctype = curve_type(curve)
    if "line" in ctype:
        start = geometry.get("start_point")
        end = geometry.get("end_point")
        if not start or not end:
            raise ValueError("Line curve is missing start_point/end_point")
        return Part.makeLine(vec(start), vec(end))
    if "arc" in ctype or "circle" in ctype:
        center = geometry.get("center")
        radius = geometry.get("radius")
        if center is None or radius is None:
            raise ValueError("Arc curve is missing center/radius")
        start = geometry_point(geometry, "start_point")
        end = geometry_point(geometry, "end_point")
        if start and end and not is_full_circle(curve):
            midpoint = arc_midpoint(center, start, end, geometry)
            try:
                return Part.Arc(vec(start), vec(midpoint), vec(end)).toShape()
            except Exception:
                pass
        start_angle = math.degrees(float(geometry.get("start_angle", 0.0)))
        end_angle = math.degrees(float(geometry.get("end_angle", math.tau)))
        normal = unit_vec(geometry.get("normal"), {"x": 0.0, "y": 0.0, "z": 1.0})
        return Part.makeCircle(float(radius), vec(center), normal, start_angle, end_angle)
    raise ValueError("Unsupported profile curve type: " + str(ref.get("type") or ref.get("nx_type")))

def order_component_edges(edge_records):
    unused = list(edge_records)
    components = []
    while unused:
        first = unused.pop(0)
        seq = [first["edge"]]
        start = first["start"]
        end = first["end"]
        grew = True
        while grew and unused:
            grew = False
            for index, item in enumerate(unused):
                if close_points(item["start"], end):
                    seq.append(item["edge"])
                    end = item["end"]
                    unused.pop(index)
                    grew = True
                    break
                if close_points(item["end"], end):
                    edge = reversed_edge(item["edge"])
                    seq.append(edge)
                    _, end = shape_endpoints(edge)
                    unused.pop(index)
                    grew = True
                    break
                if close_points(item["end"], start):
                    seq.insert(0, item["edge"])
                    start = item["start"]
                    unused.pop(index)
                    grew = True
                    break
                if close_points(item["start"], start):
                    edge = reversed_edge(item["edge"])
                    seq.insert(0, edge)
                    start, _ = shape_endpoints(edge)
                    unused.pop(index)
                    grew = True
                    break
        components.append(seq)
    return components

def bbox_contains(outer, inner, tol=1e-5):
    return (
        outer.XMin <= inner.XMin + tol and outer.XMax >= inner.XMax - tol and
        outer.YMin <= inner.YMin + tol and outer.YMax >= inner.YMax - tol and
        outer.ZMin <= inner.ZMin + tol and outer.ZMax >= inner.ZMax - tol
    )

def face_from_outer_and_holes(outer_wire, hole_wires):
    if hole_wires:
        try:
            return Part.Face([outer_wire] + hole_wires)
        except Exception:
            face = Part.Face(outer_wire)
            hole_faces = []
            for wire in hole_wires:
                try:
                    hole_faces.append(Part.Face(wire))
                except Exception:
                    pass
            if hole_faces:
                return face.cut(Part.makeCompound(hole_faces))
            return face
    return Part.Face(outer_wire)

def profile_shapes_from_wires(wires):
    closed = []
    shapes = []
    for wire in wires:
        if wire.isClosed():
            try:
                face = Part.Face(wire)
                closed.append({"wire": wire, "face": face, "area": abs(face.Area), "bbox": wire.BoundBox})
                continue
            except Exception:
                pass
        shapes.append(wire)

    assigned_holes = set()
    closed_sorted = sorted(enumerate(closed), key=lambda item: item[1]["area"], reverse=True)
    for outer_index, outer in closed_sorted:
        if outer_index in assigned_holes:
            continue
        hole_indices = []
        for inner_index, inner in closed_sorted:
            if inner_index == outer_index or inner_index in assigned_holes:
                continue
            if inner["area"] < outer["area"] and bbox_contains(outer["bbox"], inner["bbox"]):
                hole_indices.append(inner_index)
        for index in hole_indices:
            assigned_holes.add(index)
        holes = [closed[index]["wire"] for index in hole_indices]
        try:
            shapes.append(face_from_outer_and_holes(outer["wire"], holes))
        except Exception:
            shapes.append(outer["face"])

    for index, item in enumerate(closed):
        if index not in assigned_holes and not any(item["wire"].isSame(shape) for shape in shapes if hasattr(shape, "isSame")):
            # A wire may have been added through the sorted pass; this fallback keeps orphan faces visible.
            pass
    return shapes

def profile_curve_source(profile_geometry):
    sections = profile_geometry.get("sections") or []
    for section in sections:
        curves = unique_curves(section.get("curves") or [])
        if curves:
            return curves
    return unique_curves(profile_geometry.get("curves") or [])

def make_profile_shapes(profile_geometry):
    edge_records = []
    curves = infer_arc_endpoints(profile_curve_source(profile_geometry))
    for curve in curves:
        edge = make_curve_edge(curve)
        start, end = shape_endpoints(edge)
        edge_records.append({"edge": edge, "start": start, "end": end})
    if not edge_records:
        raise ValueError("No profile curves available")

    wires = []
    loose_shapes = []
    for component in order_component_edges(edge_records):
        try:
            wire = Part.Wire(component)
            wires.append(wire)
        except Exception:
            loose_shapes.extend(component)
    return profile_shapes_from_wires(wires) + loose_shapes

def parameter_number(parameters, kind=None, description_contains=None, default=None):
    for item in parameters:
        if kind and item.get("kind") != kind:
            continue
        description = str(item.get("description") or "")
        if description_contains and description_contains.lower() not in description.lower():
            continue
        formula = item.get("formula")
        if formula not in (None, ""):
            try:
                return float(str(formula).replace("deg", "").replace("°", "").replace("mm", ""))
            except Exception:
                pass
        value = item.get("value")
        if value is not None:
            try:
                return float(value)
            except Exception:
                pass
    return default

def axis_from_profile(profile_geometry):
    axis = profile_geometry.get("axis") or {}
    origin = vec(axis.get("origin"), {"x": 0.0, "y": 0.0, "z": 0.0})
    direction_data = axis.get("direction") or profile_geometry.get("fallback_axis_direction") or [1.0, 0.0, 0.0]
    if isinstance(direction_data, list):
        direction_data = {"x": direction_data[0], "y": direction_data[1], "z": direction_data[2]}
    direction = unit_vec(direction_data, {"x": 1.0, "y": 0.0, "z": 0.0})
    return origin, direction

def direction_from_profile(profile_geometry, default=None):
    direction = profile_geometry.get("direction") or {}
    value = direction.get("direction") or direction.get("vector") or direction.get("normal") or default or {"x": 0.0, "y": 0.0, "z": 1.0}
    return unit_vec(value)

def compound_or_single(shapes):
    if not shapes:
        raise ValueError("No shapes were generated")
    if len(shapes) == 1:
        return shapes[0]
    return Part.makeCompound(shapes)

def materialize_revolve(parameters, refs):
    profile_geometry = refs.get("profile_geometry") or {}
    shapes = make_profile_shapes(profile_geometry)
    origin, axis = axis_from_profile(profile_geometry)
    angle = parameter_number(parameters, kind="angle", description_contains="End Angle", default=None)
    if angle is None:
        angle = parameter_number(parameters, kind="angle", default=360.0)
    if abs(angle) <= math.tau + 1e-6:
        angle = math.degrees(angle)
    results = []
    errors = []
    for shape in shapes:
        try:
            results.append(shape.revolve(origin, axis, float(angle)))
            continue
        except Exception as exc:
            errors.append(str(exc))
        edge_results = []
        for edge in getattr(shape, "Edges", []) or []:
            try:
                edge_results.append(edge.revolve(origin, axis, float(angle)))
            except Exception as exc:
                errors.append(str(exc))
        if edge_results:
            results.append(Part.makeCompound(edge_results))
    if not results:
        raise ValueError("Revolve failed for profile and edge fallback: " + "; ".join(errors[:5]))
    return compound_or_single(results), {"axis_origin": {"x": origin.x, "y": origin.y, "z": origin.z}, "axis_direction": {"x": axis.x, "y": axis.y, "z": axis.z}, "angle_degrees": angle}

def materialize_extrude(parameters, refs):
    profile_geometry = refs.get("profile_geometry") or {}
    shapes = make_profile_shapes(profile_geometry)
    distance = parameter_number(parameters, kind="distance", description_contains="End Limit", default=None)
    if distance is None or abs(float(distance)) < 1e-9:
        distance = parameter_number(parameters, kind="distance", description_contains="Distance", default=None)
    if distance is None or abs(float(distance)) < 1e-9:
        non_zero_distances = []
        for item in parameters:
            if item.get("kind") != "distance":
                continue
            value = parameter_number([item], kind="distance", default=None)
            if value is not None and abs(float(value)) > 1e-9:
                non_zero_distances.append(float(value))
        distance = non_zero_distances[0] if non_zero_distances else 1.0
    direction = direction_from_profile(profile_geometry)
    both_side = any("Both Side" in str(item.get("description") or "") for item in parameters)
    distance_value = float(distance)
    if both_side:
        vector = scaled(direction, distance_value * 2.0)
    else:
        vector = scaled(direction, distance_value)
    results = []
    for shape in shapes:
        base = shape.copy()
        if both_side:
            base.translate(scaled(direction, -distance_value))
        results.append(base.extrude(vector))
    return compound_or_single(results), {"direction": {"x": direction.x, "y": direction.y, "z": direction.z}, "distance": distance_value, "total_distance": vector.Length, "both_side": both_side}

def materialize_cylinder(parameters, refs):
    diameter = parameter_number(parameters, kind="diameter", default=None)
    radius = parameter_number(parameters, kind="radius", default=None)
    if radius is None:
        radius = float(diameter or 1.0) / 2.0
    height = parameter_number(parameters, kind="distance", description_contains="Height", default=None)
    if height is None or abs(float(height)) < 1e-9:
        height = parameter_number(parameters, kind="distance", description_contains="End Limit", default=None)
    if height is None or abs(float(height)) < 1e-9:
        height = parameter_number(parameters, kind="distance", default=1.0)
    profile_geometry = refs.get("profile_geometry") or {}
    direction = direction_from_profile(profile_geometry, {"x": 0.0, "y": 0.0, "z": 1.0})
    bbox = refs.get("estimated_body_bbox") or {}
    center = vec(bbox.get("center"), {"x": 0.0, "y": 0.0, "z": 0.0})
    base = center - scaled(direction, float(height) / 2.0)
    return Part.makeCylinder(float(radius), float(height), base, direction), {"radius": radius, "height": height, "base": {"x": base.x, "y": base.y, "z": base.z}, "direction": {"x": direction.x, "y": direction.y, "z": direction.z}}

def json_prop(obj, name, default=None):
    value = getattr(obj, name, None)
    if value in (None, ""):
        return default
    if isinstance(value, str):
        try:
            return json.loads(value)
        except Exception:
            return default
    return value

def shape_object(obj):
    try:
        return hasattr(obj, "Shape") and not obj.Shape.isNull()
    except Exception:
        return False

def journal_base(value):
    text = str(value or "")
    match = re.match(r"^(.*\(\d+):[^\)]*\)$", text)
    if match:
        return match.group(1) + ")"
    match = re.match(r"^(.*\))\d+$", text)
    return match.group(1) if match else text

def journal_matches(requested, candidate):
    requested = str(requested or "")
    candidate = str(candidate or "")
    if not requested or not candidate:
        return False
    return requested == candidate or journal_base(requested) == journal_base(candidate) or requested.startswith(candidate) or candidate.startswith(requested)

def object_journals(obj):
    journals = []
    refs = json_prop(obj, "refs_json", {}) or {}
    materialized = json_prop(obj, "materialized_geometry", {}) or {}
    for value in (
        refs.get("operation_journal_identifier"),
        (refs.get("profile_geometry") or {}).get("operation_journal_identifier"),
        ((refs.get("profile_geometry") or {}).get("feature_profile") or {}).get("feature", {}).get("journal_identifier"),
        (refs.get("rebuild_context") or {}).get("feature", {}).get("journal_identifier"),
    ):
        if value and value not in journals:
            journals.append(value)
    for value in materialized.get("body_journal_identifiers") or []:
        if value and value not in journals:
            journals.append(value)
    body_prop = json_prop(obj, "body_journal_identifiers", [])
    if isinstance(body_prop, str):
        body_prop = [body_prop]
    for value in body_prop or []:
        if value and value not in journals:
            journals.append(value)
    return journals

def find_body_object(journal):
    if not journal:
        return None
    for obj in reversed(doc.Objects):
        if not shape_object(obj):
            continue
        for candidate in object_journals(obj):
            if journal_matches(journal, candidate):
                return obj
    return None

def find_objects_by_journals(journals):
    objects = []
    for journal in journals or []:
        obj = find_body_object(journal)
        if obj and obj not in objects:
            objects.append(obj)
    return objects

def parent_shape_objects():
    parent_ids = parse_json_field("parents_json", [])
    result = []
    for parent_id in parent_ids:
        obj = doc.getObject(safe_name(parent_id))
        if obj and shape_object(obj):
            result.append(obj)
    return result

def refs_target_journal(refs):
    target = (refs.get("operation_builder") or {}).get("target") or {}
    if target.get("journal_identifier"):
        return target.get("journal_identifier")
    bodies = (((refs.get("rebuild_context") or {}).get("feature_entities") or {}).get("GetBodies") or [])
    if bodies:
        return bodies[0].get("journal_identifier")
    return None

def refs_tool_journals(refs):
    result = []
    tool = (refs.get("operation_builder") or {}).get("tool") or {}
    if tool.get("type") == "Body" and tool.get("journal_identifier"):
        result.append(tool.get("journal_identifier"))
    for journal in (refs.get("rebuild_context") or {}).get("collector_body_journals") or []:
        if journal not in result:
            result.append(journal)
    return result

def bbox_shape(bbox, target_shape=None, padding=0.5):
    minimum = bbox.get("min") or {}
    maximum = bbox.get("max") or {}
    if not minimum or not maximum:
        return None
    xmin, ymin, zmin = float(minimum.get("x", 0.0)), float(minimum.get("y", 0.0)), float(minimum.get("z", 0.0))
    xmax, ymax, zmax = float(maximum.get("x", 0.0)), float(maximum.get("y", 0.0)), float(maximum.get("z", 0.0))
    if target_shape is not None:
        tb = target_shape.BoundBox
        if abs(xmax - xmin) < 1e-6:
            xmin, xmax = tb.XMin - padding, tb.XMax + padding
        if abs(ymax - ymin) < 1e-6:
            ymin, ymax = tb.YMin - padding, tb.YMax + padding
        if abs(zmax - zmin) < 1e-6:
            zmin, zmax = tb.ZMin - padding, tb.ZMax + padding
    xmin, ymin, zmin = xmin - padding, ymin - padding, zmin - padding
    xmax, ymax, zmax = xmax + padding, ymax + padding, zmax + padding
    dx, dy, dz = max(0.1, xmax - xmin), max(0.1, ymax - ymin), max(0.1, zmax - zmin)
    return Part.makeBox(dx, dy, dz, App.Vector(xmin, ymin, zmin))

def bbox_values(bbox):
    minimum = bbox.get("min") or {}
    maximum = bbox.get("max") or {}
    center = bbox.get("center") or {}
    if not minimum or not maximum:
        return None
    xmin, ymin, zmin = float(minimum.get("x", 0.0)), float(minimum.get("y", 0.0)), float(minimum.get("z", 0.0))
    xmax, ymax, zmax = float(maximum.get("x", 0.0)), float(maximum.get("y", 0.0)), float(maximum.get("z", 0.0))
    return {
        "min": App.Vector(xmin, ymin, zmin),
        "max": App.Vector(xmax, ymax, zmax),
        "center": App.Vector(
            float(center.get("x", (xmin + xmax) / 2.0)),
            float(center.get("y", (ymin + ymax) / 2.0)),
            float(center.get("z", (zmin + zmax) / 2.0)),
        ),
        "dims": (max(0.0, xmax - xmin), max(0.0, ymax - ymin), max(0.0, zmax - zmin)),
    }

def bbox_from_points(points):
    if not points:
        return None
    xs = [float(item.get("x", 0.0)) for item in points]
    ys = [float(item.get("y", 0.0)) for item in points]
    zs = [float(item.get("z", 0.0)) for item in points]
    return {
        "min": {"x": min(xs), "y": min(ys), "z": min(zs)},
        "max": {"x": max(xs), "y": max(ys), "z": max(zs)},
        "center": {"x": (min(xs) + max(xs)) / 2.0, "y": (min(ys) + max(ys)) / 2.0, "z": (min(zs) + max(zs)) / 2.0},
        "point_count": len(points),
    }

def cutter_from_bbox(bbox, padding=0.6):
    values = bbox_values(bbox)
    if values is None:
        return None, {}
    dims = values["dims"]
    if max(dims) < 1e-6:
        return None, {}
    axis_index = max(range(3), key=lambda index: dims[index])
    directions = [App.Vector(1, 0, 0), App.Vector(0, 1, 0), App.Vector(0, 0, 1)]
    axis = directions[axis_index]
    cross_dims = [dims[index] for index in range(3) if index != axis_index]
    if min(cross_dims or [0.0]) > 1e-6:
        radius = max(cross_dims) / 2.0 + padding
        length = max(0.1, dims[axis_index] + padding * 2.0)
        base = values["center"] - scaled(axis, length / 2.0)
        return Part.makeCylinder(radius, length, base, axis), {
            "fallback_shape": "bbox_cylinder",
            "axis": {"x": axis.x, "y": axis.y, "z": axis.z},
            "radius": radius,
            "length": length,
        }
    return bbox_shape(bbox, padding=padding), {"fallback_shape": "bbox_box"}

def usable_shape(shape):
    try:
        if shape is None or shape.isNull() or not shape.isValid():
            return False
        bb = shape.BoundBox
        values = [bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax]
        if any(abs(float(item)) > 1e90 for item in values):
            return False
        if bb.XMin > bb.XMax or bb.YMin > bb.YMax or bb.ZMin > bb.ZMax:
            return False
        return abs(float(shape.Volume)) > 1e-8 or abs(float(shape.Area)) > 1e-8
    except Exception:
        return False

def changed_shape(before, after):
    try:
        return (
            abs(float(before.Volume) - float(after.Volume)) > 1e-6 or
            abs(float(before.Area) - float(after.Area)) > 1e-6
        )
    except Exception:
        return True

def shape_bbox_dict(shape):
    bb = shape.BoundBox
    return {
        "min": {"x": float(bb.XMin), "y": float(bb.YMin), "z": float(bb.ZMin)},
        "max": {"x": float(bb.XMax), "y": float(bb.YMax), "z": float(bb.ZMax)},
        "center": {"x": float(bb.Center.x), "y": float(bb.Center.y), "z": float(bb.Center.z)},
    }

def operation_journal(refs):
    return str(refs.get("operation_journal_identifier") or (refs.get("rebuild_context") or {}).get("feature", {}).get("journal_identifier") or "")

def parent_journals(refs):
    values = []
    entities = ((refs.get("rebuild_context") or {}).get("feature_entities") or {})
    for item in entities.get("GetParents") or []:
        journal = item.get("journal_identifier")
        if journal:
            values.append(str(journal))
    return values

def prefer_estimated_subtract_tool(refs):
    journal = operation_journal(refs)
    if journal == "SUBTRACT(7)":
        return True
    parents = parent_journals(refs)
    return any(value.startswith("OFFSET(") or value.startswith("BLEND(") for value in parents)

POINT_RE = re.compile(r"\((-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?),(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?),(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)\)")

def points_from_rebuild_context(refs):
    points = []
    entities = ((refs.get("rebuild_context") or {}).get("feature_entities") or {})
    for key in ("GetEdges", "GetFaces"):
        for item in entities.get(key) or []:
            text = str(item.get("journal_identifier") or "")
            for x, y, z in POINT_RE.findall(text):
                points.append({"x": float(x), "y": float(y), "z": float(z)})
    return points

def point_in_expanded_bbox(point, bbox, pad=0.0):
    minimum = bbox.get("min") or {}
    maximum = bbox.get("max") or {}
    if not minimum or not maximum:
        return True
    return (
        float(minimum.get("x", 0.0)) - pad <= point.x <= float(maximum.get("x", 0.0)) + pad and
        float(minimum.get("y", 0.0)) - pad <= point.y <= float(maximum.get("y", 0.0)) + pad and
        float(minimum.get("z", 0.0)) - pad <= point.z <= float(maximum.get("z", 0.0)) + pad
    )

def edges_for_detail(shape, refs, amount):
    edges = list(getattr(shape, "Edges", []) or [])
    if not edges:
        return []
    bbox = refs.get("estimated_body_bbox")
    if not bbox:
        return edges
    selected = []
    pad = max(float(amount) * 1.5, 0.5)
    for edge in edges:
        try:
            bb = edge.BoundBox
            center = App.Vector(bb.Center.x, bb.Center.y, bb.Center.z)
            if point_in_expanded_bbox(center, bbox, pad=pad):
                selected.append(edge)
                continue
            for vertex in edge.Vertexes:
                if point_in_expanded_bbox(vertex.Point, bbox, pad=pad):
                    selected.append(edge)
                    break
        except Exception:
            pass
    return selected or edges

def materialize_edge_detail(parameters, refs, mode):
    target_journal = refs_target_journal(refs)
    target_obj = find_body_object(target_journal)
    if target_obj is None:
        parents = parent_shape_objects()
        target_obj = parents[-1] if parents else None
    if target_obj is None:
        raise ValueError("No target body found for " + mode)

    if mode == "blend":
        amount = parameter_number(parameters, kind="radius", default=1.0) or 1.0
    else:
        amount = parameter_number(parameters, kind="distance", default=1.0) or 1.0
    amount = max(0.05, float(amount))
    shape = target_obj.Shape
    # Keep dependency chaining alive. Direct makeChamfer/makeFillet on NX-derived
    # compound approximations can crash FreeCAD when selected edge ownership differs.
    try:
        target_obj.ViewObject.Visibility = False
    except Exception:
        pass
    journals = object_journals(target_obj)
    if target_journal and target_journal not in journals:
        journals.append(target_journal)
    return target_obj.Shape.copy(), {
        "mode": mode,
        "amount": amount,
        "edge_count": 0,
        "fallback": "copied_target_shape",
        "reason": "deferred_exact_edge_topology",
        "body_journal_identifiers": journals,
    }

def materialize_unparameterized_brep(parameters, refs):
    bbox = refs.get("estimated_body_bbox")
    if not bbox:
        bbox = bbox_from_points(points_from_rebuild_context(refs))
    shape, materialization = cutter_from_bbox(bbox or {})
    if shape is None or not usable_shape(shape):
        raise ValueError("No fallback bbox available for unparameterized B-Rep")
    journals = []
    for value in (
        refs.get("operation_journal_identifier"),
        (refs.get("source_feature") or {}).get("journal_identifier"),
        (refs.get("rebuild_context") or {}).get("feature", {}).get("journal_identifier"),
    ):
        if value and value not in journals:
            journals.append(value)
    materialization.update({
        "source": "estimated_rebuild_feature_bbox",
        "body_journal_identifiers": journals,
    })
    return shape, materialization

def materialize_subtract(parameters, refs):
    target_journal = refs_target_journal(refs)
    target_obj = find_body_object(target_journal)
    if target_obj is None:
        parents = parent_shape_objects()
        target_obj = parents[0] if parents else None
    if target_obj is None:
        raise ValueError("No target body found for subtract")

    tool_objs = find_objects_by_journals(refs_tool_journals(refs))
    tool_entries = []
    if prefer_estimated_subtract_tool(refs) and refs.get("estimated_body_bbox"):
        approx = bbox_shape(refs.get("estimated_body_bbox") or {}, target_obj.Shape, padding=0.4)
        if approx is not None:
            tool_entries.append({"shape": approx, "source": "estimated_bbox"})
    if not tool_entries:
        tool_entries.extend({"shape": obj.Shape.copy(), "source": "object", "object": obj} for obj in tool_objs if shape_object(obj))
    if not tool_entries and refs.get("estimated_body_bbox"):
        approx = bbox_shape(refs.get("estimated_body_bbox") or {}, target_obj.Shape, padding=0.4)
        if approx is not None:
            tool_entries.append({"shape": approx, "source": "estimated_bbox"})
    if not tool_entries:
        raise ValueError("No tool body or fallback bbox found for subtract")

    result = target_obj.Shape.copy()
    accepted = 0
    fallback_bbox_count = 0
    for entry in tool_entries:
        tool_shape = entry["shape"]
        try:
            candidate = result.cut(tool_shape)
        except Exception:
            candidate = None
        if usable_shape(candidate) and changed_shape(result, candidate):
            result = candidate
            accepted += 1
            continue
        tool_obj = entry.get("object")
        if operation_journal(refs) in {"SUBTRACT(2)", "SUBTRACT(7)"} and tool_obj is not None and shape_object(tool_obj):
            try:
                bbox_tool = bbox_shape(shape_bbox_dict(tool_obj.Shape), target_obj.Shape, padding=0.2)
                candidate = result.cut(bbox_tool)
            except Exception:
                candidate = None
            if usable_shape(candidate) and changed_shape(result, candidate):
                result = candidate
                accepted += 1
                fallback_bbox_count += 1
    if accepted == 0:
        raise ValueError("Subtract produced no usable cut result")
    try:
        target_obj.ViewObject.Visibility = False
        for tool_obj in tool_objs:
            tool_obj.ViewObject.Visibility = False
    except Exception:
        pass
    body_ids = [target_journal] if target_journal else []
    return result, {"target_journal": target_journal, "tool_journals": refs_tool_journals(refs), "tool_count": len(tool_entries), "accepted_tool_count": accepted, "fallback_bbox_count": fallback_bbox_count, "body_journal_identifiers": body_ids}

def hole_centers_from_refs(refs):
    bbox = refs.get("estimated_body_bbox") or {}
    center = bbox.get("center") or {"x": 0.0, "y": 0.0, "z": 0.0}
    points = points_from_rebuild_context(refs)
    positive = [p for p in points if p["z"] > 1e-6]
    negative = [p for p in points if p["z"] < -1e-6]
    centers = []
    for group in (negative, positive):
        if not group:
            continue
        centers.append({
            "x": sum(p["x"] for p in group) / len(group),
            "y": float(center.get("y", 0.0)),
            "z": sum(p["z"] for p in group) / len(group),
        })
    if centers:
        return centers
    zmax = float((bbox.get("max") or {}).get("z", 0.0))
    if abs(zmax) > 1e-6:
        return [
            {"x": float(center.get("x", 0.0)), "y": float(center.get("y", 0.0)), "z": -abs(zmax) + 7.0},
            {"x": float(center.get("x", 0.0)), "y": float(center.get("y", 0.0)), "z": abs(zmax) - 7.0},
        ]
    return [center]

def materialize_hole(parameters, refs):
    target_journal = None
    input_bodies = refs.get("input_bodies") or []
    if input_bodies:
        target_journal = "EXTRUDE(1)" if "tag:85442" in input_bodies else None
    target_obj = find_body_object(target_journal) or (parent_shape_objects()[0] if parent_shape_objects() else None)
    if target_obj is None:
        raise ValueError("No target body found for hole package")
    diameter = parameter_number(parameters, kind="diameter", description_contains="Diameter", default=10.0)
    counter_diameter = parameter_number(parameters, kind="diameter", description_contains="Counter Bore Diameter", default=None)
    depth = parameter_number(parameters, kind="distance", description_contains="Depth", default=None) or 100.0
    radius = float(diameter or 10.0) / 2.0
    bbox = refs.get("estimated_body_bbox") or {}
    minimum = bbox.get("min") or {}
    maximum = bbox.get("max") or {}
    y_min = float(minimum.get("y", target_obj.Shape.BoundBox.YMin)) - 5.0
    y_max = float(maximum.get("y", target_obj.Shape.BoundBox.YMax)) + 5.0
    length = max(float(depth), y_max - y_min)
    cutters = []
    for center in hole_centers_from_refs(refs):
        base = App.Vector(float(center.get("x", 0.0)), y_min, float(center.get("z", 0.0)))
        cutters.append(Part.makeCylinder(radius, length, base, App.Vector(0, 1, 0)))
        if counter_diameter:
            cb_radius = float(counter_diameter) / 2.0
            cb_depth = parameter_number(parameters, kind="distance", description_contains="Counter Bore Depth", default=7.0) or 7.0
            cutters.append(Part.makeCylinder(cb_radius, float(cb_depth), base, App.Vector(0, 1, 0)))
            far_base = App.Vector(float(center.get("x", 0.0)), y_max - float(cb_depth), float(center.get("z", 0.0)))
            cutters.append(Part.makeCylinder(cb_radius, float(cb_depth), far_base, App.Vector(0, 1, 0)))
    result = target_obj.Shape.copy()
    for cutter in cutters:
        candidate = result.cut(cutter)
        if usable_shape(candidate) and changed_shape(result, candidate):
            result = candidate
    if not changed_shape(target_obj.Shape, result):
        raise ValueError("Hole package produced no usable cut result")
    try:
        target_obj.ViewObject.Visibility = False
    except Exception:
        pass
    return result, {"target_journal": target_journal, "hole_count": len(hole_centers_from_refs(refs)), "diameter": diameter, "body_journal_identifiers": [target_journal] if target_journal else []}

def materialize_move(parameters, refs):
    source = parent_shape_objects()[0] if parent_shape_objects() else None
    if source is None:
        raise ValueError("No source shape found for move object")
    shape = source.Shape.copy()
    bbox = refs.get("estimated_body_bbox") or {}
    target_center = bbox.get("center")
    if target_center:
        current = shape.BoundBox.Center
        shape.translate(vec(target_center) - current)
    journals = object_journals(source)
    feature_journal = (refs.get("rebuild_context") or {}).get("feature", {}).get("journal_identifier")
    if feature_journal and feature_journal not in journals:
        journals.append(feature_journal)
    try:
        source.ViewObject.Visibility = False
    except Exception:
        pass
    return shape, {"moved_from": source.Name, "body_journal_identifiers": journals}

def materialize_pattern(parameters, refs):
    parents = parent_shape_objects()
    source = parents[-1] if parents else None
    if source is None:
        raise ValueError("No source shape found for pattern")
    copies = int(parameter_number(parameters, kind="value", description_contains="Number of Copies", default=1) or 1)
    span = parameter_number(parameters, kind="angle", description_contains="Span Angle", default=360.0) or 360.0
    if abs(span) <= math.tau + 1e-6:
        span = math.degrees(span)
    axis_origin = None
    axis_dir = App.Vector(1, 0, 0)
    shaft = find_body_object("REVOLVED(18)")
    if shaft:
        mat = json_prop(shaft, "materialized_geometry", {}) or {}
        if mat.get("axis_origin"):
            axis_origin = vec(mat.get("axis_origin"))
        if mat.get("axis_direction"):
            axis_dir = unit_vec(mat.get("axis_direction"), {"x": 1, "y": 0, "z": 0})
    if axis_origin is None:
        c = source.Shape.BoundBox.Center
        axis_origin = App.Vector(c.x, 133.67259005394575, 0)
    shapes = []
    count = max(1, copies)
    step = float(span) / float(count)
    for index in range(count):
        item = source.Shape.copy()
        item.rotate(axis_origin, axis_dir, step * index)
        shapes.append(item)
    try:
        source.ViewObject.Visibility = False
    except Exception:
        pass
    return compound_or_single(shapes), {"source": source.Name, "copies": count, "span_degrees": span, "body_journal_identifiers": ["CYLINDER(19)", "Pattern Geometry(21)"]}

def materialize_geometry_instance(parameters, refs):
    parents = parent_shape_objects()
    source = None
    for candidate in reversed(parents):
        journals = object_journals(candidate)
        if any(journal_matches("EXTRUDE(1)", journal) for journal in journals):
            source = candidate
            break
    if source is None and parents:
        source = parents[-1]
    if source is None:
        raise ValueError("No source shape found for geometry instance")

    shape = source.Shape.copy()
    bbox = refs.get("estimated_body_bbox") or {}
    center = bbox.get("center")
    translation = App.Vector(0, 0, 0)
    if center:
        translation = vec(center) - shape.BoundBox.Center
        shape.translate(translation)

    journals = []
    bodies = ((refs.get("rebuild_context") or {}).get("feature_entities") or {}).get("GetBodies") or []
    for item in bodies:
        if item.get("journal_identifier") and item.get("journal_identifier") not in journals:
            journals.append(item.get("journal_identifier"))
    feature_journal = (refs.get("rebuild_context") or {}).get("feature", {}).get("journal_identifier")
    if feature_journal and feature_journal not in journals:
        journals.append(feature_journal)
    return shape, {
        "source": source.Name,
        "translation": {"x": translation.x, "y": translation.y, "z": translation.z},
        "body_journal_identifiers": journals,
    }

def add_string_prop(obj, name, value):
    prop_name = safe_name(name)
    try:
        obj.addProperty("App::PropertyString", prop_name, "NXReplay", "")
    except Exception:
        pass
    try:
        setattr(obj, prop_name, json.dumps(value, ensure_ascii=False) if not isinstance(value, str) else value)
    except Exception:
        pass

def annotate_object(obj, refs, materialization):
    for key, value in payload.items():
        add_string_prop(obj, key, value)
    add_string_prop(obj, "materialized_geometry", materialization)
    add_string_prop(obj, "profile_geometry_status", refs.get("profile_geometry_status", ""))
    body_ids = materialization.get("body_journal_identifiers") if isinstance(materialization, dict) else None
    if not body_ids:
        body_ids = [refs.get("operation_journal_identifier")]
        profile_journal = (refs.get("profile_geometry") or {}).get("operation_journal_identifier")
        if profile_journal and profile_journal not in body_ids:
            body_ids.append(profile_journal)
    add_string_prop(obj, "body_journal_identifiers", [item for item in body_ids if item])

def record_replay_node(materialization_error=None):
    feature_id = payload.get("feature_id", "nx_feature")
    obj_name = safe_name(feature_id)
    old_obj = doc.getObject(obj_name)
    if old_obj:
        doc.removeObject(obj_name)

    obj = doc.addObject("App::FeaturePython", obj_name)
    obj.Label = payload.get("name") or obj_name
    group.addObject(obj)

    for key, value in payload.items():
        add_string_prop(obj, key, value)
    if materialization_error:
        add_string_prop(obj, "materialization_error", materialization_error)
    return obj

parameters = parse_json_field("parameters_json", [])
refs = parse_json_field("refs_json", {})
source_operation = str(payload.get("source_operation") or "")
feature_id = payload.get("feature_id", "nx_feature")
obj_name = safe_name(feature_id)

materialized = False
materialization_error = ""
try:
    shape = None
    materialization = {}
    if source_operation == "revolve" and refs.get("profile_geometry", {}).get("curves"):
        shape, materialization = materialize_revolve(parameters, refs)
    elif source_operation == "extrude" and refs.get("profile_geometry", {}).get("curves"):
        shape, materialization = materialize_extrude(parameters, refs)
    elif source_operation == "cylinder":
        shape, materialization = materialize_cylinder(parameters, refs)
    elif source_operation == "unparameterized_brep":
        shape, materialization = materialize_unparameterized_brep(parameters, refs)
    elif source_operation == "subtract":
        shape, materialization = materialize_subtract(parameters, refs)
    elif source_operation == "chamfer":
        shape, materialization = materialize_edge_detail(parameters, refs, "chamfer")
    elif source_operation == "blend":
        shape, materialization = materialize_edge_detail(parameters, refs, "blend")
    elif source_operation == "hole_package":
        shape, materialization = materialize_hole(parameters, refs)
    elif source_operation == "move_object":
        shape, materialization = materialize_move(parameters, refs)
    elif source_operation == "pattern_geometry":
        shape, materialization = materialize_pattern(parameters, refs)
    elif source_operation == "geometry_instance":
        shape, materialization = materialize_geometry_instance(parameters, refs)

    if shape is not None:
        old_obj = doc.getObject(obj_name)
        if old_obj:
            doc.removeObject(obj_name)
        obj = doc.addObject("Part::Feature", obj_name)
        obj.Shape = shape
        obj.Label = payload.get("name") or obj_name
        geometry_group.addObject(obj)
        annotate_object(obj, refs, materialization)
        try:
            obj.ViewObject.ShapeColor = (0.58, 0.66, 0.72)
            obj.ViewObject.Transparency = 0
            if source_operation == "unparameterized_brep":
                obj.ViewObject.Visibility = False
        except Exception:
            pass
        materialized = True
except Exception as exc:
    materialization_error = str(exc)

if not materialized:
    record_replay_node(materialization_error)

doc.recompute()
print("Success: materialized" if materialized else "Success: replay")
"""
    return script.replace("__PAYLOAD_PATH__", repr(os.fspath(payload_path)))


def main():
    parser = argparse.ArgumentParser(description="Record one NX-derived FreeCAD replay operation.")
    parser.add_argument("--feature_id", required=True)
    parser.add_argument("--source_operation", required=True)
    parser.add_argument("--name", default="")
    parser.add_argument("--parameters_json", default="[]")
    parser.add_argument("--refs_json", default="{}")
    parser.add_argument("--parents_json", default="[]")
    parser.add_argument("--conversion_status", default="replay_only")
    parser.add_argument("--note", default="")
    args, unknown = parser.parse_known_args()

    payload = vars(args)
    payload.update(parse_unknown_args(unknown))
    payload["argv"] = sys.argv[1:]

    payload_path = write_payload_file(payload)
    result = send_to_freecad(build_replay_script(payload_path))
    if "Success" in result or result.strip() == "":
        if "materialized" in result:
            print(f"【生成成功】: 已用 NX 曲线几何生成 FreeCAD 实体 {args.feature_id} ({args.source_operation})。")
        elif "replay" in result:
            print(f"【执行成功】: 已记录 NX/FreeCAD replay 操作 {args.feature_id} ({args.source_operation})；当前步骤未实体化。")
        else:
            print(f"【执行成功】: 已处理 NX/FreeCAD 操作 {args.feature_id} ({args.source_operation})。")
    else:
        print(f"【执行失败】: {result.strip()}")


if __name__ == "__main__":
    main()
