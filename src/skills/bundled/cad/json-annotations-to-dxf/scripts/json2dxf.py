"""Render annotation JSON, including structured tolerances, onto DXF."""

import argparse
import copy
import json
import math
import os
import re

import ezdxf


PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), os.pardir, os.pardir, os.pardir)
)
DEFAULT_JSON_INPUT = os.path.join(
    PROJECT_ROOT,
    "Output",
    "JSON",
    "L118001S01摆臂体_hole_annotaions.json",
)
DEFAULT_DXF_INPUT = os.path.join(PROJECT_ROOT, "data", "DXF", "L118001S01摆臂体.dxf")
DEFAULT_DXF_OUTPUT = os.path.join(PROJECT_ROOT, "Output", "DXF", "L118001S01摆臂体一_hole_annotations.dxf")

DIMENSION_LAYER = "Hole_Dimension"
CENTERLINE_LAYER = "Hole_Centerline"
TEXT_LAYER = "Hole_Text"
LINE_DIMENSION_LAYER = "Line_Dimension"
ARC_DIMENSION_LAYER = "Arc_Dimension"

ANNOTATION_LAYER_COLOR = 4
CENTERLINE_LAYER_COLOR = 1
DIM_TEXT_HEIGHT = 3.5
DIM_ARROW_SIZE = 3.5
CENTERLINE_EXTENSION = 2.0
BASE_DIM_OFFSET = 8.0
DIM_OFFSET_GAP = 6.0
DIM_INTERVAL_MARGIN = 2.0
CALLOUT_MARGIN = 12.0
CALLOUT_MIN_Y_GAP = 7.0
DEFAULT_SCALE = 2.0
LINE_DIMENSION_MODES = {
    "LINE_PAIR_DISTANCE",
    "PARALLEL_LINE_DISTANCE",
    "VERTICAL_LINE_DISTANCE",
    "HORIZONTAL_LINE_DISTANCE",
}
ARC_DIMENSION_MODES = {
    "ARC_RADIUS",
    "ARC_DIAMETER",
    "ARC_LENGTH",
    "ARC_CORNER_TO_TOP",
}
LINE_LAYOUT_TOL = 1e-6


def resolve_json_path(path):
    if os.path.exists(path):
        return path

    alternates = []
    if "annotaions" in path:
        alternates.append(path.replace("annotaions", "annotations"))
    if "annotations" in path:
        alternates.append(path.replace("annotations", "annotaions"))

    for alternate in alternates:
        if os.path.exists(alternate):
            return alternate

    return path


def load_annotation_json(path):
    resolved_path = resolve_json_path(path)
    with open(resolved_path, "r", encoding="utf-8") as file:
        return json.load(file), resolved_path


def json_input_paths(json_input):
    if isinstance(json_input, (list, tuple)):
        paths = list(json_input)
    else:
        paths = [json_input]
    if not paths:
        raise ValueError("至少需要一个输入 JSON。")
    return [str(path) for path in paths]


def load_annotation_inputs(json_input):
    loaded = []
    for path in json_input_paths(json_input):
        data, resolved_path = load_annotation_json(path)
        loaded.append((data, resolved_path))
    if len(loaded) == 1:
        return loaded[0][0], [loaded[0][1]]
    return merge_annotation_documents(loaded), [path for _, path in loaded]


def part_bbox_from_annotation_data(annotation_data):
    bbox = annotation_data.get("part", {}).get("bbox")
    if not bbox:
        return None
    return {
        "min_x": float(bbox["min_x"]),
        "max_x": float(bbox["max_x"]),
        "min_y": float(bbox["min_y"]),
        "max_y": float(bbox["max_y"]),
    }


def merge_annotation_bbox(left, right):
    if left is None:
        return copy.deepcopy(right)
    if right is None:
        return copy.deepcopy(left)
    return {
        "min_x": min(float(left["min_x"]), float(right["min_x"])),
        "max_x": max(float(left["max_x"]), float(right["max_x"])),
        "min_y": min(float(left["min_y"]), float(right["min_y"])),
        "max_y": max(float(left["max_y"]), float(right["max_y"])),
    }


def enrich_annotation_bbox(bbox):
    if bbox is None:
        return None
    min_x = float(bbox["min_x"])
    max_x = float(bbox["max_x"])
    min_y = float(bbox["min_y"])
    max_y = float(bbox["max_y"])
    return {
        "min_x": min_x,
        "max_x": max_x,
        "min_y": min_y,
        "max_y": max_y,
        "width": max_x - min_x,
        "height": max_y - min_y,
        "center": [(min_x + max_x) / 2.0, (min_y + max_y) / 2.0],
    }


def annotation_value_signature(target):
    for key in ("dimension_value", "distance", "x_distance", "y_distance"):
        value = target.get(key)
        if value is not None:
            try:
                return round(float(value), 6)
            except (TypeError, ValueError):
                return str(value)
    return None


def point_signature(point):
    if not point or len(point) < 2:
        return None
    try:
        return (round(float(point[0]), 6), round(float(point[1]), 6))
    except (TypeError, ValueError):
        return tuple(point[:2])


def annotation_target_signature(target):
    value = annotation_value_signature(target)
    mode = normalized_dimension_mode(target)

    if mode in ARC_DIMENSION_MODES and target.get("arc_id") is not None:
        return ("arc", str(target.get("arc_id")), value)

    try:
        p1, p2 = line_target_points(target)
    except Exception:
        p1, p2 = None, None
    points = [point_signature(p1), point_signature(p2)]
    if all(points):
        return ("points", tuple(sorted(points)), value)

    line_ids = target.get("line_ids")
    if isinstance(line_ids, list) and line_ids:
        return ("line_ids", tuple(sorted(str(item) for item in line_ids)), value)

    edge_ids = [target.get("start_edge_id"), target.get("end_edge_id")]
    if all(edge_ids):
        return ("edge_ids", tuple(sorted(str(item) for item in edge_ids)), value)

    return ("id", str(target.get("id")), value)


def unique_annotation_targets(annotation_targets):
    unique_targets = []
    seen_signatures = set()
    for target in annotation_targets:
        signature = annotation_target_signature(target)
        if signature in seen_signatures:
            continue
        seen_signatures.add(signature)
        unique_targets.append(target)
    return unique_targets


def unique_merged_id(item, source_path, seen_ids, fallback_prefix):
    original_id = item.get("id") or fallback_prefix
    candidate = str(original_id)
    if candidate not in seen_ids:
        seen_ids.add(candidate)
        return candidate, None

    source_name = os.path.splitext(os.path.basename(source_path))[0]
    candidate = f"{source_name}_{original_id}"
    suffix = 2
    while candidate in seen_ids:
        candidate = f"{source_name}_{suffix}_{original_id}"
        suffix += 1
    seen_ids.add(candidate)
    return candidate, str(original_id)


def copy_merged_item(item, source_path, seen_ids, fallback_prefix):
    merged_item = copy.deepcopy(item)
    unique_id, original_id = unique_merged_id(merged_item, source_path, seen_ids, fallback_prefix)
    merged_item["id"] = unique_id
    if original_id is not None:
        merged_item["original_id"] = original_id
    merged_item["source_annotation_json"] = source_path
    return merged_item


def source_metadata_entries(loaded):
    entries = []
    for data, path in loaded:
        metadata = data.get("metadata", {})
        entries.append(
            {
                "path": path,
                "processor": metadata.get("processor"),
                "source_metadata": metadata.get("source_metadata", {}),
                "source_summary": metadata.get("source_summary", {}),
            }
        )
    return entries


def common_source_metadata(loaded):
    source_metadata = [
        data.get("metadata", {}).get("source_metadata", {})
        for data, _ in loaded
        if isinstance(data.get("metadata", {}).get("source_metadata", {}), dict)
    ]
    if not source_metadata:
        return {}
    first = source_metadata[0]
    filenames = {item.get("filename") for item in source_metadata if item.get("filename")}
    if len(filenames) <= 1:
        return copy.deepcopy(first)
    raise ValueError(f"多个输入 JSON 来自不同 DXF，不能合并: {', '.join(sorted(filenames))}")


def merge_annotation_documents(loaded):
    merged_annotations = []
    merged_targets = []
    seen_annotation_ids = set()
    seen_target_ids = set()
    seen_target_signatures = set()
    merged_bbox = None

    for data, path in loaded:
        annotations = data.get("annotations", [])
        if isinstance(annotations, list):
            for index, annotation in enumerate(annotations, start=1):
                merged_annotations.append(
                    copy_merged_item(annotation, path, seen_annotation_ids, f"ANNOTATION_{index:03d}")
                )

        targets = data.get("annotation_targets", [])
        if isinstance(targets, list):
            for index, target in enumerate(targets, start=1):
                signature = annotation_target_signature(target)
                if signature in seen_target_signatures:
                    continue
                seen_target_signatures.add(signature)
                merged_targets.append(
                    copy_merged_item(target, path, seen_target_ids, f"TARGET_{index:03d}")
                )

        merged_bbox = merge_annotation_bbox(
            merged_bbox,
            part_bbox_from_annotation_data(data),
        )

    return {
        "metadata": {
            "processor": os.path.basename(__file__),
            "merge_strategy": "annotation_json_union",
            "source_metadata": common_source_metadata(loaded),
            "merged_sources": source_metadata_entries(loaded),
        },
        "part": {
            "bbox": enrich_annotation_bbox(merged_bbox),
        },
        "annotations": merged_annotations,
        "annotation_targets": merged_targets,
    }


def source_dxf_from_metadata(annotation_data):
    filename = (
        annotation_data.get("metadata", {})
        .get("source_metadata", {})
        .get("filename")
    )
    if not filename:
        return DEFAULT_DXF_INPUT
    return os.path.join(PROJECT_ROOT, "data", "DXF", filename)


def ensure_layer(doc, name, color=7, linetype=None):
    if name in doc.layers:
        return

    attributes = {"color": color}
    if linetype:
        attributes["linetype"] = linetype
    doc.layers.add(name, **attributes)


def set_layer_color(doc, name, color):
    if name in doc.layers:
        doc.layers.get(name).dxf.color = int(color)


def ensure_center_linetype(doc):
    if "CENTER" in doc.linetypes:
        return
    doc.linetypes.add(
        "CENTER",
        pattern=[2.0, 1.25, -0.25, 0.25, -0.25],
        description="Center ____ _ ____ _ ____",
    )


def setup_layers(doc):
    ensure_center_linetype(doc)
    ensure_layer(doc, DIMENSION_LAYER, color=ANNOTATION_LAYER_COLOR)
    ensure_layer(doc, CENTERLINE_LAYER, color=CENTERLINE_LAYER_COLOR, linetype="CENTER")
    ensure_layer(doc, TEXT_LAYER, color=ANNOTATION_LAYER_COLOR)
    ensure_layer(doc, LINE_DIMENSION_LAYER, color=ANNOTATION_LAYER_COLOR)
    ensure_layer(doc, ARC_DIMENSION_LAYER, color=ANNOTATION_LAYER_COLOR)
    set_layer_color(doc, CENTERLINE_LAYER, CENTERLINE_LAYER_COLOR)
    for layer_name in (
        DIMENSION_LAYER,
        TEXT_LAYER,
        LINE_DIMENSION_LAYER,
        ARC_DIMENSION_LAYER,
    ):
        set_layer_color(doc, layer_name, ANNOTATION_LAYER_COLOR)


def format_number(value, precision=2):
    number = round(float(value), precision)
    if number.is_integer():
        return str(int(number))
    return f"{number:.{precision}f}".rstrip("0").rstrip(".")


def normalize_dxf_text(text):
    return (
        str(text)
        .replace("Ø", "%%C")
        .replace("Φ", "%%C")
        .replace("°", "%%D")
        .replace("±", "%%P")
        .replace("×", "x")
    )


NUMBER_PATTERN = re.compile(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)")


def target_text_override(target):
    for key in ("dimension_text", "text_override", "tolerance_annotation_value"):
        value = target.get(key)
        if value is not None and str(value) != "":
            return str(value)
    return None


def split_tolerance_text(text):
    if text is None:
        return None, None
    text = str(text)
    for marker in ("±", "%%P"):
        index = text.find(marker)
        if index >= 0:
            return text[:index], text[index:]
    return text, None


def tolerance_suffix(target):
    general_tolerance = target.get("general_tolerance")
    if isinstance(general_tolerance, dict):
        deviation_text = general_tolerance.get("deviation_text")
        if deviation_text is not None and str(deviation_text) != "":
            return str(deviation_text)

    _, suffix = split_tolerance_text(target_text_override(target))
    return suffix


def decimal_precision_from_text(text, default=2):
    match = NUMBER_PATTERN.search(str(text or ""))
    if not match:
        return int(default)
    number = match.group(0)
    if "." not in number:
        return int(default)
    return max(int(default), len(number.split(".", 1)[1].rstrip("0")))


def scaled_tolerance_text(target, scale, nominal_value, precision=2, default_symbol=""):
    suffix = tolerance_suffix(target)
    if not suffix:
        return None

    base_text = target.get("dimension_text_base")
    if not base_text:
        base_text, _ = split_tolerance_text(target_text_override(target))
    if not base_text:
        base_text = f"{default_symbol}{format_number(nominal_value, precision)}"

    match = NUMBER_PATTERN.search(str(base_text))
    if not match:
        return f"{base_text}{suffix}"

    precision = decimal_precision_from_text(base_text, precision)
    scaled_value = format_number(float(nominal_value) * float(scale), precision)
    return f"{base_text[:match.start()]}{scaled_value}{base_text[match.end():]}{suffix}"


def diameter_text(annotation, scale=1.0):
    diameters = annotation.get("diameters") or []
    if not diameters:
        radii = annotation.get("radii") or []
        diameters = [float(radius) * 2.0 for radius in radii]

    diameter_tolerances = annotation.get("diameter_tolerances")
    if diameters and isinstance(diameter_tolerances, list) and diameter_tolerances:
        values = []
        for index, diameter in enumerate(diameters):
            tolerance = (
                diameter_tolerances[index]
                if index < len(diameter_tolerances) and isinstance(diameter_tolerances[index], dict)
                else {}
            )
            text = scaled_tolerance_text(
                {
                    "dimension_text_base": f"Φ{format_number(float(diameter))}",
                    "general_tolerance": tolerance,
                },
                scale,
                float(diameter),
                precision=2,
                default_symbol="Φ",
            )
            values.append(text or f"Φ{format_number(float(diameter) * float(scale))}")
        return " / ".join(values)

    override_values = annotation.get("diameter_texts")
    if diameters and isinstance(override_values, list) and override_values:
        values = []
        for index, text in enumerate(override_values):
            if str(text) == "":
                continue
            diameter = float(diameters[index]) if index < len(diameters) else None
            if diameter is None:
                values.append(str(text))
                continue
            values.append(
                scaled_tolerance_text(
                    {"dimension_text": text},
                    scale,
                    diameter,
                    precision=2,
                    default_symbol="Φ",
                )
                or str(text)
            )
        return " / ".join(values)

    override = annotation.get("diameter_text")
    if override is not None and str(override) != "":
        return str(override)

    if not diameters:
        return ""

    values = [f"%%C{format_number(float(diameter) * float(scale))}" for diameter in diameters]
    return " / ".join(values)


def polar_point(center, radius, angle_deg):
    angle_rad = math.radians(angle_deg)
    return (
        float(center[0]) + float(radius) * math.cos(angle_rad),
        float(center[1]) + float(radius) * math.sin(angle_rad),
    )


def entity_bbox_points(entity):
    try:
        entity_type = entity.dxftype()
        if entity_type == "LINE":
            return [
                (float(entity.dxf.start.x), float(entity.dxf.start.y)),
                (float(entity.dxf.end.x), float(entity.dxf.end.y)),
            ]
        if entity_type == "CIRCLE":
            center = entity.dxf.center
            radius = float(entity.dxf.radius)
            return [
                (float(center.x) - radius, float(center.y) - radius),
                (float(center.x) + radius, float(center.y) + radius),
            ]
        if entity_type == "ARC":
            center = entity.dxf.center
            radius = float(entity.dxf.radius)
            start_angle = float(entity.dxf.start_angle) % 360.0
            end_angle = float(entity.dxf.end_angle) % 360.0
            points = [
                polar_point((center.x, center.y), radius, start_angle),
                polar_point((center.x, center.y), radius, end_angle),
            ]

            def contains_angle(angle):
                if start_angle <= end_angle:
                    return start_angle <= angle <= end_angle
                return angle >= start_angle or angle <= end_angle

            for angle in (0.0, 90.0, 180.0, 270.0):
                if contains_angle(angle):
                    points.append(polar_point((center.x, center.y), radius, angle))
            return points
        if entity_type == "LWPOLYLINE":
            return [(float(point[0]), float(point[1])) for point in entity.get_points("xy")]
    except Exception:
        return []
    return []


def modelspace_bbox(msp):
    points = []
    for entity in msp:
        points.extend(entity_bbox_points(entity))
    if not points:
        return None
    xs = [point[0] for point in points]
    ys = [point[1] for point in points]
    return {
        "min_x": min(xs),
        "max_x": max(xs),
        "min_y": min(ys),
        "max_y": max(ys),
        "center": [(min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0],
    }


def part_bbox_from_data(annotation_data, doc):
    bbox = annotation_data.get("part", {}).get("bbox")
    if bbox:
        return {
            "min_x": float(bbox["min_x"]),
            "max_x": float(bbox["max_x"]),
            "min_y": float(bbox["min_y"]),
            "max_y": float(bbox["max_y"]),
            "center": [float(bbox["center"][0]), float(bbox["center"][1])],
        }
    return modelspace_bbox(doc.modelspace())


def edge_point_from_dimension(center, dimension):
    axis = dimension.get("axis")
    value = float(dimension.get("value", 0.0))
    reference = str(dimension.get("from", ""))
    x, y = float(center[0]), float(center[1])

    if axis == "x":
        if reference.startswith("left"):
            return (x - value, y)
        return (x + value, y)

    if axis == "y":
        if reference.startswith("bottom"):
            return (x, y - value)
        return (x, y + value)

    return None


def dimension_layout_side(annotation, dimension):
    axis = dimension.get("axis")
    horizontal_position = (
        annotation.get("relative_position", {})
        .get("horizontal_divider")
    )
    if horizontal_position == "above":
        if axis == "x":
            return "top"
        if axis == "y":
            return "left"

    references = annotation.get("reference_edges", {})
    if axis == "x":
        return references.get("y", "top")
    if axis == "y":
        return references.get("x", "left")
    return "top"


def dimension_interval(annotation, dimension):
    center = tuple(float(value) for value in annotation["center"])
    edge_point = edge_point_from_dimension(center, dimension)
    if edge_point is None:
        return None

    axis = dimension.get("axis")
    if axis == "x":
        return tuple(sorted((center[0], edge_point[0])))
    if axis == "y":
        return tuple(sorted((center[1], edge_point[1])))
    return None


def intervals_overlap(left, right, margin=DIM_INTERVAL_MARGIN):
    return min(left[1], right[1]) - max(left[0], right[0]) >= -float(margin)


def dimension_signature(annotation, dimension):
    interval = dimension_interval(annotation, dimension)
    if interval is None:
        return None
    value = target_numeric(dimension, "value")
    return (
        str(dimension.get("axis", "")).lower(),
        tuple(round(float(item), 6) for item in interval),
        None if value is None else round(float(value), 6),
    )


def unique_annotation_dimensions(annotations):
    unique_annotations = copy.deepcopy(annotations)
    seen_signatures = set()
    for annotation in unique_annotations:
        unique_dimensions = []
        for dimension in annotation.get("dimensions", []):
            signature = dimension_signature(annotation, dimension)
            if signature is not None and signature in seen_signatures:
                continue
            if signature is not None:
                seen_signatures.add(signature)
            unique_dimensions.append(dimension)
        annotation["dimensions"] = unique_dimensions
    return unique_annotations


def dimension_item_size(dimension, interval):
    value = target_numeric(dimension, "value")
    if value is None:
        return float(interval[1]) - float(interval[0])
    return abs(float(value))


def required_outer_dimension_lane(item, lanes):
    lane_index = 0
    for index, lane in enumerate(lanes):
        for placed in lane:
            if item["size"] <= placed["size"] + LINE_LAYOUT_TOL:
                continue
            lane_index = max(lane_index, index + 1)
    return lane_index


def build_dimension_layout(annotations):
    side_items = {"top": [], "bottom": [], "left": [], "right": []}
    layout = {}

    for annotation_index, annotation in enumerate(annotations):
        for dimension_index, dimension in enumerate(annotation.get("dimensions", [])):
            interval = dimension_interval(annotation, dimension)
            if interval is None:
                continue
            side = dimension_layout_side(annotation, dimension)
            item = {
                "key": (annotation_index, dimension_index),
                "side": side,
                "interval": interval,
                "length": interval[1] - interval[0],
                "size": dimension_item_size(dimension, interval),
                "center": annotation.get("center", [0, 0]),
            }
            side_items.setdefault(side, []).append(item)

    lane_counts = {}
    for side, items in side_items.items():
        lanes = []
        sorted_items = sorted(
            items,
            key=lambda item: (item["size"], item["length"], item["interval"][0], item["key"]),
        )
        for item in sorted_items:
            lane_index = None
            min_lane_index = required_outer_dimension_lane(item, lanes)
            for index in range(min_lane_index, len(lanes)):
                lane = lanes[index]
                if not any(
                    intervals_conflict(item["interval"], placed["interval"])
                    for placed in lane
                ):
                    lane_index = index
                    lane.append(item)
                    break
            if lane_index is None:
                lane_index = len(lanes)
                lanes.append([item])
            layout[item["key"]] = {"side": side, "lane": lane_index}
        lane_counts[side] = len(lanes)

    return layout, lane_counts


def aligned_distance_to_coordinate(p1, p2, axis, coordinate, fallback_distance):
    dx = float(p2[0]) - float(p1[0])
    dy = float(p2[1]) - float(p1[1])
    length = math.hypot(dx, dy)
    if length <= 1e-9:
        return fallback_distance

    normal = (-dy / length, dx / length)
    if axis == "x" and abs(normal[1]) > 1e-9:
        return (float(coordinate) - float(p1[1])) / normal[1]
    if axis == "y" and abs(normal[0]) > 1e-9:
        return (float(coordinate) - float(p1[0])) / normal[0]
    return fallback_distance


def aligned_distance_to_base_point(p1, p2, base_point, fallback_distance=BASE_DIM_OFFSET):
    dx = float(p2[0]) - float(p1[0])
    dy = float(p2[1]) - float(p1[1])
    length = math.hypot(dx, dy)
    if length <= 1e-9:
        return fallback_distance

    normal = (-dy / length, dx / length)
    return (
        (float(base_point[0]) - float(p1[0])) * normal[0]
        + (float(base_point[1]) - float(p1[1])) * normal[1]
    )


def dimension_offset(annotation, dimension, dimension_key, dimension_layout, part_bbox):
    center = tuple(float(value) for value in annotation["center"])
    edge_point = edge_point_from_dimension(center, dimension)
    fallback_distance = BASE_DIM_OFFSET
    if edge_point is None:
        return fallback_distance

    placement = dimension_layout.get(dimension_key, {})
    side = placement.get("side", dimension_layout_side(annotation, dimension))
    lane = int(placement.get("lane", 0))
    outside_offset = float(placement.get("offset", BASE_DIM_OFFSET + lane * DIM_OFFSET_GAP))

    if not part_bbox:
        return outside_offset

    if side == "top":
        return aligned_distance_to_coordinate(
            center,
            edge_point,
            "x",
            part_bbox["max_y"] + outside_offset,
            fallback_distance,
        )
    if side == "bottom":
        return aligned_distance_to_coordinate(
            center,
            edge_point,
            "x",
            part_bbox["min_y"] - outside_offset,
            fallback_distance,
        )
    if side == "right":
        return aligned_distance_to_coordinate(
            center,
            edge_point,
            "y",
            part_bbox["max_x"] + outside_offset,
            fallback_distance,
        )
    if side == "left":
        return aligned_distance_to_coordinate(
            center,
            edge_point,
            "y",
            part_bbox["min_x"] - outside_offset,
            fallback_distance,
        )
    return outside_offset


def add_center_mark(msp, center, radii):
    x, y = float(center[0]), float(center[1])
    max_radius = max([float(radius) for radius in radii] or [1.0])
    length = max_radius + CENTERLINE_EXTENSION

    msp.add_line(
        (x - length, y),
        (x + length, y),
        dxfattribs={"layer": CENTERLINE_LAYER},
    )
    msp.add_line(
        (x, y - length),
        (x, y + length),
        dxfattribs={"layer": CENTERLINE_LAYER},
    )


def add_dimension(msp, annotation, dimension, dimension_key, dimension_layout, part_bbox, scale):
    center = tuple(float(value) for value in annotation["center"])
    edge_point = edge_point_from_dimension(center, dimension)
    if edge_point is None:
        return False
    value = float(dimension.get("value", 0.0))
    text = scaled_tolerance_text(dimension, scale, value)
    if text is None:
        text = target_text_override(dimension)
    if text is None:
        text = format_number(value * float(scale))

    dim = msp.add_aligned_dim(
        p1=center,
        p2=edge_point,
        distance=dimension_offset(
            annotation,
            dimension,
            dimension_key,
            dimension_layout,
            part_bbox,
        ),
        text=normalize_dxf_text(text),
        dxfattribs={"layer": DIMENSION_LAYER},
        override={
            "dimtxt": DIM_TEXT_HEIGHT,
            "dimasz": DIM_ARROW_SIZE,
        },
    )
    dim.render()
    return True


def estimate_text_width(text):
    visible_text = (
        str(text)
        .replace("%%C", "O")
        .replace("%%D", "deg")
        .replace("%%P", "+-")
        .replace("Φ", "O")
        .replace("Ø", "O")
        .replace("±", "+-")
    )
    return max(len(visible_text) * DIM_TEXT_HEIGHT * 0.75, DIM_TEXT_HEIGHT * 2.0)


def build_callout_layout(annotations, part_bbox, lane_counts, scale):
    if not part_bbox:
        return {}

    groups = {"left": [], "right": []}
    center_x = part_bbox["center"][0]
    for annotation_index, annotation in enumerate(annotations):
        text = diameter_text(annotation, scale)
        if not text:
            continue

        x, y = (float(value) for value in annotation["center"])
        side = "right" if x >= center_x else "left"
        groups[side].append(
            {
                "annotation_index": annotation_index,
                "center": (x, y),
                "side": side,
                "text": text,
            }
        )

    layout = {}
    for side, items in groups.items():
        current_y = None
        sorted_items = sorted(items, key=lambda item: (-item["center"][1], item["center"][0]))
        for item in sorted_items:
            preferred_y = item["center"][1]
            if current_y is None:
                text_y = preferred_y
            else:
                text_y = min(preferred_y, current_y - CALLOUT_MIN_Y_GAP)
            current_y = text_y

            side_lane_count = lane_counts.get(side, 0)
            x_offset = CALLOUT_MARGIN + (side_lane_count + 1) * DIM_OFFSET_GAP
            text_width = estimate_text_width(item["text"])
            if side == "right":
                text_x = part_bbox["max_x"] + x_offset
                leader_end = (text_x - DIM_TEXT_HEIGHT, text_y)
            else:
                text_x = part_bbox["min_x"] - x_offset - text_width
                leader_end = (text_x + text_width + DIM_TEXT_HEIGHT, text_y)

            layout[item["annotation_index"]] = {
                "insert": (text_x, text_y),
                "leader_end": leader_end,
            }

    return layout


def add_hole_callout(msp, annotation, callout_layout, annotation_index, scale):
    text = diameter_text(annotation, scale)
    if not text:
        return False

    center_x, center_y = (float(value) for value in annotation["center"])
    layout = callout_layout.get(annotation_index)
    if layout:
        insert = layout["insert"]
        leader_end = layout["leader_end"]
    else:
        insert = (
            center_x + CALLOUT_MARGIN,
            center_y + CALLOUT_MARGIN / 2.0,
        )
        leader_end = insert

    msp.add_line(
        (center_x, center_y),
        leader_end,
        dxfattribs={"layer": TEXT_LAYER},
    )
    msp.add_text(
        normalize_dxf_text(text),
        dxfattribs={
            "layer": TEXT_LAYER,
            "insert": insert,
            "height": DIM_TEXT_HEIGHT,
        },
    )
    return True


def add_hole_annotations(doc, annotations, part_bbox, scale, dimension_layout=None, lane_counts=None):
    msp = doc.modelspace()
    setup_layers(doc)

    if dimension_layout is None or lane_counts is None:
        dimension_layout, lane_counts = build_dimension_layout(annotations)
    callout_layout = build_callout_layout(annotations, part_bbox, lane_counts, scale)
    dimension_count = 0
    callout_count = 0
    for annotation_index, annotation in enumerate(annotations):
        center = annotation.get("center")
        if not center or len(center) != 2:
            print(f"警告: {annotation.get('id', '<unknown>')} 缺少孔中心，已跳过。")
            continue

        add_center_mark(msp, center, annotation.get("radii") or [])
        if add_hole_callout(msp, annotation, callout_layout, annotation_index, scale):
            callout_count += 1

        for dimension_index, dimension in enumerate(annotation.get("dimensions", [])):
            dimension_key = (annotation_index, dimension_index)
            if add_dimension(
                msp,
                annotation,
                dimension,
                dimension_key,
                dimension_layout,
                part_bbox,
                scale,
            ):
                dimension_count += 1

    return dimension_count, callout_count


def target_point(target, key):
    point = target.get(key)
    if not point or len(point) < 2:
        return None
    return (float(point[0]), float(point[1]))


def target_numeric(target, *keys):
    for key in keys:
        value = target.get(key)
        if value is None:
            continue
        try:
            return float(value)
        except (TypeError, ValueError):
            continue
    return None


def normalized_dimension_mode(target):
    return str(target.get("dimension_mode", "")).upper()


def target_dimension_base_point(target, p1, p2):
    base_point = target_point(target, "dimension_base_point")
    if base_point is not None:
        return base_point

    projection = target_numeric(
        target,
        "outside_dimension_projection",
        "dimension_projection",
    )
    if projection is not None:
        if normalized_dimension_mode(target) == "HORIZONTAL_LINE_DISTANCE":
            return (projection, (float(p1[1]) + float(p2[1])) / 2.0)
        return ((float(p1[0]) + float(p2[0])) / 2.0, projection)

    if normalized_dimension_mode(target) == "HORIZONTAL_LINE_DISTANCE":
        return (
            max(float(p1[0]), float(p2[0])) + BASE_DIM_OFFSET,
            (float(p1[1]) + float(p2[1])) / 2.0,
        )

    return (
        (float(p1[0]) + float(p2[0])) / 2.0,
        max(float(p1[1]), float(p2[1])) + BASE_DIM_OFFSET,
    )


def vector_unit(p1, p2):
    dx = float(p2[0]) - float(p1[0])
    dy = float(p2[1]) - float(p1[1])
    length = math.hypot(dx, dy)
    if length <= 1e-9:
        return None
    return (dx / length, dy / length)


def unit_from_angle(angle):
    radians = math.radians(float(angle))
    return (math.cos(radians), math.sin(radians))


def normalized_axis_angle(axis):
    angle = math.degrees(math.atan2(float(axis[1]), float(axis[0]))) % 180.0
    if abs(angle - 180.0) <= LINE_LAYOUT_TOL:
        angle = 0.0
    return angle


def axis_group_key(axis):
    angle = normalized_axis_angle(axis)
    if abs(angle) <= 1e-4 or abs(angle - 180.0) <= 1e-4:
        angle = 0.0
    elif abs(angle - 90.0) <= 1e-4:
        angle = 90.0
    return round(angle, 4)


def line_target_points(target):
    if normalized_dimension_mode(target) == "VERTICAL_LINE_DISTANCE":
        return vertical_line_target_points(target)
    if normalized_dimension_mode(target) == "HORIZONTAL_LINE_DISTANCE":
        return horizontal_line_target_points(target)
    return (
        target_point(target, "measurement_start_point"),
        target_point(target, "measurement_end_point"),
    )


def line_target_axis(target, p1, p2):
    mode = normalized_dimension_mode(target)
    if mode in {"VERTICAL_LINE_DISTANCE", "HORIZONTAL_LINE_DISTANCE"}:
        angle = target_numeric(target, "linear_dimension_angle", "dimension_angle")
        if angle is not None:
            return unit_from_angle(angle)
    return vector_unit(p1, p2)


def line_target_interval(p1, p2, axis):
    values = [
        float(p1[0]) * float(axis[0]) + float(p1[1]) * float(axis[1]),
        float(p2[0]) * float(axis[0]) + float(p2[1]) * float(axis[1]),
    ]
    return (min(values), max(values))


def axis_is_horizontal(axis):
    return abs(float(axis[0])) >= abs(float(axis[1]))


def explicit_line_side(target):
    side = str(target.get("dimension_side", "")).lower()
    if side in {"top", "bottom", "left", "right"}:
        return side

    projection = str(target.get("projection_relation", "")).upper()
    if "TOP" in projection:
        return "top"
    if "BOTTOM" in projection:
        return "bottom"
    if "RIGHT" in projection:
        return "right"
    if "LEFT" in projection:
        return "left"
    return None


def line_target_side(target, p1, p2, axis, base_point, part_bbox):
    side = explicit_line_side(target)
    if side is not None:
        return side

    if axis_is_horizontal(axis):
        reference_y = part_bbox["center"][1] if part_bbox else (float(p1[1]) + float(p2[1])) / 2.0
        return "top" if float(base_point[1]) >= reference_y else "bottom"

    reference_x = part_bbox["center"][0] if part_bbox else (float(p1[0]) + float(p2[0])) / 2.0
    return "right" if float(base_point[0]) >= reference_x else "left"


def side_preferred_offset(side, base_point, part_bbox):
    if not part_bbox:
        return BASE_DIM_OFFSET
    if side == "top":
        return float(base_point[1]) - float(part_bbox["max_y"])
    if side == "bottom":
        return float(part_bbox["min_y"]) - float(base_point[1])
    if side == "right":
        return float(base_point[0]) - float(part_bbox["max_x"])
    if side == "left":
        return float(part_bbox["min_x"]) - float(base_point[0])
    return BASE_DIM_OFFSET


def intervals_conflict(left, right, tol=LINE_LAYOUT_TOL):
    overlap = min(float(left[1]), float(right[1])) - max(float(left[0]), float(right[0]))
    return overlap > float(tol)


def line_target_size(target, interval_length):
    value = target_numeric(target, "dimension_value", "distance", "x_distance", "y_distance")
    if value is None:
        return float(interval_length)
    return abs(float(value))


def required_outer_lane(item, lanes):
    lane_index = 0
    for index, lane in enumerate(lanes):
        for placed in lane:
            if item["size"] <= placed["size"] + LINE_LAYOUT_TOL:
                continue
            if intervals_conflict(item["interval"], placed["interval"]):
                lane_index = max(lane_index, index + 1)
    return lane_index


def dimension_base_for_side(item, offset):
    p1 = item["p1"]
    p2 = item["p2"]
    side = item["side"]
    part_bbox = item["part_bbox"]
    midpoint = (
        (float(p1[0]) + float(p2[0])) / 2.0,
        (float(p1[1]) + float(p2[1])) / 2.0,
    )

    if part_bbox:
        if side == "top":
            return (midpoint[0], float(part_bbox["max_y"]) + float(offset))
        if side == "bottom":
            return (midpoint[0], float(part_bbox["min_y"]) - float(offset))
        if side == "right":
            return (float(part_bbox["max_x"]) + float(offset), midpoint[1])
        if side == "left":
            return (float(part_bbox["min_x"]) - float(offset), midpoint[1])

    axis = item["axis"]
    normal = (-float(axis[1]), float(axis[0]))
    if side in {"bottom", "left"}:
        normal = (-normal[0], -normal[1])
    return (
        midpoint[0] + normal[0] * float(offset),
        midpoint[1] + normal[1] * float(offset),
    )


def round_point_tuple(point):
    return [round(float(point[0]), 6), round(float(point[1]), 6)]


def point_on_dimension_line(point, base_point, axis):
    base_projection = float(base_point[0]) * float(axis[0]) + float(base_point[1]) * float(axis[1])
    point_projection = float(point[0]) * float(axis[0]) + float(point[1]) * float(axis[1])
    delta = point_projection - base_projection
    return (
        float(base_point[0]) + float(axis[0]) * delta,
        float(base_point[1]) + float(axis[1]) * delta,
    )


def apply_line_layout_to_target(target, item, lane, offset):
    base_point = dimension_base_for_side(item, offset)
    target["layout_lane"] = lane
    target["layout_side"] = item["side"]
    target["dimension_base_point"] = round_point_tuple(base_point)

    mode = normalized_dimension_mode(target)
    axis = item["axis"]
    if mode in {"VERTICAL_LINE_DISTANCE", "HORIZONTAL_LINE_DISTANCE"}:
        target["measurement_start_point"] = round_point_tuple(item["p1"])
        target["measurement_end_point"] = round_point_tuple(item["p2"])
        target["linear_dimension_angle"] = round(normalized_axis_angle(axis), 6)
        target["dimension_line_start_point"] = round_point_tuple(
            point_on_dimension_line(item["p1"], base_point, axis)
        )
        target["dimension_line_end_point"] = round_point_tuple(
            point_on_dimension_line(item["p2"], base_point, axis)
        )
        if axis_is_horizontal(axis):
            target["dimension_projection"] = round(float(base_point[1]), 6)
            target["outside_dimension_projection"] = round(float(base_point[1]), 6)
        else:
            target["dimension_projection"] = round(float(base_point[0]), 6)
            target["outside_dimension_projection"] = round(float(base_point[0]), 6)
        return

    target["dimension_distance"] = round(
        aligned_distance_to_base_point(item["p1"], item["p2"], base_point),
        6,
    )


def line_layout_item(index, target, part_bbox):
    if target.get("selected_for_annotation") is False:
        return None
    mode = normalized_dimension_mode(target)
    if mode not in LINE_DIMENSION_MODES:
        return None

    p1, p2 = line_target_points(target)
    if p1 is None or p2 is None:
        return None

    axis = line_target_axis(target, p1, p2)
    if axis is None:
        return None

    interval = line_target_interval(p1, p2, axis)
    if interval[1] - interval[0] <= LINE_LAYOUT_TOL:
        return None
    interval_length = interval[1] - interval[0]

    base_point = target_dimension_base_point(target, p1, p2)
    side = line_target_side(target, p1, p2, axis, base_point, part_bbox)
    preferred_offset = side_preferred_offset(side, base_point, part_bbox)
    if preferred_offset <= LINE_LAYOUT_TOL:
        preferred_offset = BASE_DIM_OFFSET

    return {
        "index": index,
        "target": target,
        "mode": mode,
        "p1": p1,
        "p2": p2,
        "axis": axis,
        "axis_key": axis_group_key(axis),
        "side": side,
        "interval": interval,
        "length": interval_length,
        "size": line_target_size(target, interval_length),
        "preferred_offset": preferred_offset,
        "part_bbox": part_bbox,
    }


def layout_line_annotation_targets(annotation_targets, part_bbox):
    laid_out_targets = copy.deepcopy(annotation_targets)
    groups = {}
    for index, target in enumerate(laid_out_targets):
        item = line_layout_item(index, target, part_bbox)
        if item is None:
            continue
        groups.setdefault((item["axis_key"], item["side"]), []).append(item)

    for items in groups.values():
        base_offset = min(item["preferred_offset"] for item in items)
        lanes = []
        sorted_items = sorted(
            items,
            key=lambda item: (item["size"], item["length"], item["interval"][0], item["index"]),
        )
        for item in sorted_items:
            lane_index = None
            min_lane_index = required_outer_lane(item, lanes)
            for index in range(min_lane_index, len(lanes)):
                lane = lanes[index]
                if not any(intervals_conflict(item["interval"], placed["interval"]) for placed in lane):
                    lane_index = index
                    lane.append(item)
                    break
            if lane_index is None:
                lane_index = len(lanes)
                lanes.append([item])
            apply_line_layout_to_target(
                item["target"],
                item,
                lane_index,
                base_offset + lane_index * DIM_OFFSET_GAP,
            )

    return laid_out_targets


def hole_dimension_layout_item(annotation_index, dimension_index, annotation, dimension, part_bbox):
    interval = dimension_interval(annotation, dimension)
    if interval is None or interval[1] - interval[0] <= LINE_LAYOUT_TOL:
        return None
    center = target_point(annotation, "center")
    edge_point = edge_point_from_dimension(center, dimension) if center is not None else None
    if center is None or edge_point is None:
        return None

    axis = str(dimension.get("axis", "")).lower()
    axis_key = 0.0 if axis == "x" else 90.0 if axis == "y" else None
    if axis_key is None:
        return None

    side = dimension_layout_side(annotation, dimension)
    interval_length = interval[1] - interval[0]
    return {
        "kind": "hole_dimension",
        "key": (annotation_index, dimension_index),
        "axis_key": axis_key,
        "side": side,
        "interval": interval,
        "length": interval_length,
        "size": dimension_item_size(dimension, interval),
        "preferred_offset": BASE_DIM_OFFSET,
        "part_bbox": part_bbox,
        "p1": center,
        "p2": edge_point,
    }


def required_outer_combined_lane(item, lanes):
    lane_index = 0
    for index, lane in enumerate(lanes):
        for placed in lane:
            if item["size"] <= placed["size"] + LINE_LAYOUT_TOL:
                continue
            lane_index = max(lane_index, index + 1)
    return lane_index


def apply_combined_layout_item(item, lane, offset, dimension_layout):
    if item["kind"] == "hole_dimension":
        dimension_layout[item["key"]] = {
            "side": item["side"],
            "lane": lane,
            "offset": offset,
        }
        return

    apply_line_layout_to_target(item["target"], item, lane, offset)


def combined_item_order(item):
    item_key = item["key"] if item["kind"] == "hole_dimension" else item["index"]
    return (item["size"], item["length"], item["interval"][0], item_key)


def layout_annotations_and_targets(annotations, annotation_targets, part_bbox):
    laid_out_annotations = copy.deepcopy(annotations)
    laid_out_targets = copy.deepcopy(annotation_targets)
    dimension_layout = {}
    lane_counts = {}
    groups = {}

    for annotation_index, annotation in enumerate(laid_out_annotations):
        for dimension_index, dimension in enumerate(annotation.get("dimensions", [])):
            item = hole_dimension_layout_item(
                annotation_index,
                dimension_index,
                annotation,
                dimension,
                part_bbox,
            )
            if item is None:
                continue
            groups.setdefault((item["axis_key"], item["side"]), []).append(item)

    for index, target in enumerate(laid_out_targets):
        item = line_layout_item(index, target, part_bbox)
        if item is None:
            continue
        item["kind"] = "line_target"
        groups.setdefault((item["axis_key"], item["side"]), []).append(item)

    for (_, side), items in groups.items():
        base_offset = max(BASE_DIM_OFFSET, min(item["preferred_offset"] for item in items))
        lanes = []
        sorted_items = sorted(
            items,
            key=combined_item_order,
        )
        for item in sorted_items:
            lane_index = None
            min_lane_index = required_outer_combined_lane(item, lanes)
            for index in range(min_lane_index, len(lanes)):
                lane = lanes[index]
                if not any(intervals_conflict(item["interval"], placed["interval"]) for placed in lane):
                    lane_index = index
                    lane.append(item)
                    break
            if lane_index is None:
                lane_index = len(lanes)
                lanes.append([item])

            apply_combined_layout_item(
                item,
                lane_index,
                base_offset + lane_index * DIM_OFFSET_GAP,
                dimension_layout,
            )

        lane_counts[side] = max(lane_counts.get(side, 0), len(lanes))

    return laid_out_annotations, laid_out_targets, dimension_layout, lane_counts


def vertical_edge_point(edge, projection_y):
    if not isinstance(edge, dict):
        return None

    edge_from = edge.get("from")
    edge_to = edge.get("to")
    if not edge_from or not edge_to or len(edge_from) < 2 or len(edge_to) < 2:
        return None

    try:
        x = float(edge.get("x", (float(edge_from[0]) + float(edge_to[0])) / 2.0))
        y_min = min(float(edge_from[1]), float(edge_to[1]))
        y_max = max(float(edge_from[1]), float(edge_to[1]))
    except (TypeError, ValueError):
        return None

    if projection_y is None:
        y = y_max
    else:
        y = min(max(float(projection_y), y_min), y_max)
    return (x, y)


def vertical_line_target_points(target):
    projection_y = target_numeric(
        target,
        "outside_dimension_projection",
        "dimension_projection",
    )
    base_point = target_point(target, "dimension_base_point")
    if projection_y is None and base_point is not None:
        projection_y = base_point[1]

    p1 = vertical_edge_point(target.get("start_edge"), projection_y)
    p2 = vertical_edge_point(target.get("end_edge"), projection_y)
    if p1 is not None and p2 is not None:
        return p1, p2

    return (
        target_point(target, "measurement_start_point"),
        target_point(target, "measurement_end_point"),
    )


def horizontal_edge_point(edge, projection_x):
    if not isinstance(edge, dict):
        return None

    edge_from = edge.get("from")
    edge_to = edge.get("to")
    if not edge_from or not edge_to or len(edge_from) < 2 or len(edge_to) < 2:
        return None

    try:
        y = float(edge.get("y", (float(edge_from[1]) + float(edge_to[1])) / 2.0))
        x_min = min(float(edge_from[0]), float(edge_to[0]))
        x_max = max(float(edge_from[0]), float(edge_to[0]))
    except (TypeError, ValueError):
        return None

    if projection_x is None:
        x = x_max
    else:
        x = min(max(float(projection_x), x_min), x_max)
    return (x, y)


def horizontal_line_target_points(target):
    projection_x = target_numeric(
        target,
        "outside_dimension_projection",
        "dimension_projection",
    )
    base_point = target_point(target, "dimension_base_point")
    if projection_x is None and base_point is not None:
        projection_x = base_point[0]

    p1 = horizontal_edge_point(target.get("start_edge"), projection_x)
    p2 = horizontal_edge_point(target.get("end_edge"), projection_x)
    if p1 is not None and p2 is not None:
        return p1, p2

    return (
        target_point(target, "measurement_start_point"),
        target_point(target, "measurement_end_point"),
    )


def line_target_dimension_distance(target, p1, p2):
    if target.get("dimension_distance") is not None:
        return float(target["dimension_distance"])

    base_point = target_point(target, "dimension_base_point")
    if base_point is not None:
        return aligned_distance_to_base_point(p1, p2, base_point)

    return BASE_DIM_OFFSET


def line_target_text(target, scale):
    value = (
        target.get("dimension_value")
        if target.get("dimension_value") is not None
        else target.get("distance")
    )
    if value is None:
        value = target.get("x_distance")
    if value is None:
        value = target.get("y_distance")
    if value is not None:
        text = scaled_tolerance_text(target, scale, float(value))
        if text is not None:
            return text
        override = target_text_override(target)
        if override is not None:
            return override
        return format_number(float(value) * float(scale))
    override = target_text_override(target)
    if override is not None:
        return override
    return str(target.get("annotation_instruction", ""))


def add_vertical_line_annotation_target(msp, target, scale):
    if target.get("selected_for_annotation") is False:
        return False

    p1, p2 = vertical_line_target_points(target)
    if p1 is None or p2 is None:
        print(f"警告: {target.get('id', '<unknown>')} 缺少竖直线段测量点，已跳过。")
        return False
    if abs(float(p2[0]) - float(p1[0])) <= 1e-9:
        print(f"警告: {target.get('id', '<unknown>')} 竖直线段 X 向测量距离为 0，已跳过。")
        return False

    dim = msp.add_linear_dim(
        base=target_dimension_base_point(target, p1, p2),
        p1=p1,
        p2=p2,
        angle=float(target.get("linear_dimension_angle", 0.0)),
        text=normalize_dxf_text(line_target_text(target, scale)),
        dxfattribs={"layer": target.get("dimension_layer", LINE_DIMENSION_LAYER)},
        override={
            "dimtxt": DIM_TEXT_HEIGHT,
            "dimasz": DIM_ARROW_SIZE,
        },
    )
    dim.render()
    return True


def add_horizontal_line_annotation_target(msp, target, scale):
    if target.get("selected_for_annotation") is False:
        return False

    p1, p2 = horizontal_line_target_points(target)
    if p1 is None or p2 is None:
        print(f"警告: {target.get('id', '<unknown>')} 缺少水平线段测量点，已跳过。")
        return False
    if abs(float(p2[1]) - float(p1[1])) <= 1e-9:
        print(f"警告: {target.get('id', '<unknown>')} 水平线段 Y 向测量距离为 0，已跳过。")
        return False

    dim = msp.add_linear_dim(
        base=target_dimension_base_point(target, p1, p2),
        p1=p1,
        p2=p2,
        angle=float(target.get("linear_dimension_angle", 90.0)),
        text=normalize_dxf_text(line_target_text(target, scale)),
        dxfattribs={"layer": target.get("dimension_layer", LINE_DIMENSION_LAYER)},
        override={
            "dimtxt": DIM_TEXT_HEIGHT,
            "dimasz": DIM_ARROW_SIZE,
        },
    )
    dim.render()
    return True


def add_line_annotation_target(msp, target, scale):
    if target.get("selected_for_annotation") is False:
        return False

    mode = str(target.get("dimension_mode", "")).upper()
    if mode == "VERTICAL_LINE_DISTANCE":
        return add_vertical_line_annotation_target(msp, target, scale)
    if mode == "HORIZONTAL_LINE_DISTANCE":
        return add_horizontal_line_annotation_target(msp, target, scale)

    p1 = target_point(target, "measurement_start_point")
    p2 = target_point(target, "measurement_end_point")
    if p1 is None or p2 is None:
        print(f"警告: {target.get('id', '<unknown>')} 缺少 measurement 点，已跳过。")
        return False
    if math.hypot(p2[0] - p1[0], p2[1] - p1[1]) <= 1e-9:
        print(f"警告: {target.get('id', '<unknown>')} 测量距离为 0，已跳过。")
        return False

    dim = msp.add_aligned_dim(
        p1=p1,
        p2=p2,
        distance=line_target_dimension_distance(target, p1, p2),
        text=normalize_dxf_text(line_target_text(target, scale)),
        dxfattribs={"layer": target.get("dimension_layer", LINE_DIMENSION_LAYER)},
        override={
            "dimtxt": DIM_TEXT_HEIGHT,
            "dimasz": DIM_ARROW_SIZE,
        },
    )
    dim.render()
    return True


def add_line_annotation_targets(doc, annotation_targets, scale, part_bbox=None, arrange=True):
    msp = doc.modelspace()
    setup_layers(doc)

    arranged_targets = (
        layout_line_annotation_targets(annotation_targets, part_bbox)
        if arrange
        else annotation_targets
    )
    dimension_count = 0
    for target in arranged_targets:
        mode = normalized_dimension_mode(target)
        if mode not in LINE_DIMENSION_MODES:
            continue
        if add_line_annotation_target(msp, target, scale):
            dimension_count += 1

    return dimension_count


def arc_target_text(target, scale):
    if abs(float(scale) - 1.0) <= 1e-9 and target.get("annotation_instruction"):
        return str(target["annotation_instruction"])

    value = target_numeric(target, "dimension_value")
    if value is not None:
        precision = int(target.get("dimension_precision", target.get("radius_precision", 2)))
        symbol = str(target.get("dimension_symbol") or "")
        mode = normalized_dimension_mode(target)
        if not symbol:
            if mode == "ARC_DIAMETER":
                symbol = "\u03a6"
            elif mode == "ARC_LENGTH":
                symbol = "\u2322"
            else:
                symbol = "SR" if target.get("is_spherical") else "R"
        text = scaled_tolerance_text(target, scale, float(value), precision=precision, default_symbol=symbol)
        if text is not None:
            return text
        override = target_text_override(target)
        if override is not None:
            return override
        return f"{symbol}{format_number(float(value) * float(scale), precision=precision)}"

    radius = target_numeric(target, "radius")
    if radius is not None:
        precision = int(target.get("dimension_precision", target.get("radius_precision", 2)))
        mode = normalized_dimension_mode(target)
        if mode == "ARC_DIAMETER":
            text = scaled_tolerance_text(target, scale, float(radius) * 2.0, precision=precision, default_symbol="\u03a6")
            if text is not None:
                return text
            return f"\u03a6{format_number(float(radius) * 2.0 * float(scale), precision=precision)}"
        text = scaled_tolerance_text(target, scale, float(radius), precision=precision, default_symbol="R")
        if text is not None:
            return text
        return f"R{format_number(float(radius) * float(scale), precision=precision)}"
    override = target_text_override(target)
    if override is not None:
        return override
    return str(target.get("annotation_instruction", ""))


def arc_target_center(target):
    center = target_point(target, "center")
    if center is not None:
        return center

    arc = target.get("arc", {})
    if isinstance(arc, dict):
        return target_point(arc, "center")
    return None


def arc_target_radius(target):
    value = target_numeric(target, "radius", "dimension_value")
    if value is not None:
        return value

    arc = target.get("arc", {})
    if isinstance(arc, dict):
        return target_numeric(arc, "radius")
    return None


def arc_target_angle(target):
    angle = target_numeric(target, "radius_angle", "mid_angle")
    if angle is not None:
        return angle

    arc = target.get("arc", {})
    if isinstance(arc, dict):
        angle = target_numeric(arc, "mid_angle")
        if angle is not None:
            return angle
    return 0.0


def arc_radius_point(target, center, radius, angle):
    point = target_point(target, "radius_point")
    if point is not None:
        return point
    return polar_point(center, radius, angle)


def arc_leader_end_point(target, center, radius, angle):
    point = target_point(target, "leader_end_point")
    if point is not None:
        return point
    return polar_point(center, radius + BASE_DIM_OFFSET, angle)


def arc_text_insert(target, leader_end, text):
    point = target_point(target, "text_insert")
    if point is not None:
        return point

    side = str(target.get("dimension_side", "")).lower()
    text_width = estimate_text_width(text)
    if side == "left":
        return (
            float(leader_end[0]) - DIM_TEXT_HEIGHT - text_width,
            float(leader_end[1]),
        )
    return (
        float(leader_end[0]) + DIM_TEXT_HEIGHT,
        float(leader_end[1]),
    )


def arc_target_leader_angle(target, radius_point, leader_end):
    angle = target_numeric(target, "leader_angle")
    if angle is not None:
        return angle
    return math.degrees(
        math.atan2(
            float(leader_end[1]) - float(radius_point[1]),
            float(leader_end[0]) - float(radius_point[0]),
        )
    )


def arc_target_text_rotation(target, leader_angle):
    angle = target_numeric(target, "text_rotation")
    if angle is not None:
        return angle

    angle = float(leader_angle) % 360.0
    if 90.0 < angle < 270.0:
        angle = (angle + 180.0) % 360.0
    return angle


def arrowhead_points(tip, tail, size):
    dx = float(tip[0]) - float(tail[0])
    dy = float(tip[1]) - float(tail[1])
    length = math.hypot(dx, dy)
    if length <= 1e-9:
        return None

    ux = dx / length
    uy = dy / length
    nx = -uy
    ny = ux
    base = (
        float(tip[0]) - ux * float(size),
        float(tip[1]) - uy * float(size),
    )
    half_width = float(size) * 0.42
    left = (base[0] + nx * half_width, base[1] + ny * half_width)
    right = (base[0] - nx * half_width, base[1] - ny * half_width)
    return tip, left, right, base


def scaled_arrow_size(tip, tail, size):
    length = math.hypot(float(tip[0]) - float(tail[0]), float(tip[1]) - float(tail[1]))
    if length <= 1e-9:
        return float(size)
    return min(float(size) * 0.55, length * 0.45)


def add_filled_arrowhead(msp, tip, tail, size, layer):
    points = arrowhead_points(tip, tail, size)
    if points is None:
        return tip

    tip, left, right, base = points
    msp.add_solid(
        [tip, left, right, right],
        dxfattribs={"layer": layer, "color": ANNOTATION_LAYER_COLOR},
    )
    return base


def target_polyline_points(target, key):
    raw_points = target.get(key)
    if not isinstance(raw_points, list):
        return []

    points = []
    for point in raw_points:
        if not point or len(point) < 2:
            continue
        try:
            points.append((float(point[0]), float(point[1])))
        except (TypeError, ValueError):
            continue
    return points


def add_polyline_segments(msp, points, layer):
    for start, end in zip(points, points[1:]):
        if math.hypot(float(end[0]) - float(start[0]), float(end[1]) - float(start[1])) <= 1e-9:
            continue
        msp.add_line(
            start,
            end,
            dxfattribs={"layer": layer, "color": ANNOTATION_LAYER_COLOR},
        )


def points_close(left, right, tol=1e-6):
    return math.hypot(float(left[0]) - float(right[0]), float(left[1]) - float(right[1])) <= float(tol)


def arc_dimension_line_points(target, center, radius_point, leader_end):
    points = target_polyline_points(target, "dimension_line_points")
    if len(points) >= 2:
        return points

    start = target_point(target, "dimension_line_start_point")
    end = target_point(target, "dimension_line_end_point")
    if start is not None and end is not None:
        return [start, end]

    return [leader_end, radius_point]


def outward_arrow_tail_from_dimension(dimension_points, arrow_tip):
    if len(dimension_points) < 2:
        return None

    if points_close(arrow_tip, dimension_points[0]):
        interior = dimension_points[1]
        dx = float(arrow_tip[0]) - float(interior[0])
        dy = float(arrow_tip[1]) - float(interior[1])
    elif points_close(arrow_tip, dimension_points[-1]):
        interior = dimension_points[-2]
        dx = float(arrow_tip[0]) - float(interior[0])
        dy = float(arrow_tip[1]) - float(interior[1])
    else:
        return None

    length = math.hypot(dx, dy)
    if length <= 1e-9:
        return None
    return (
        float(arrow_tip[0]) + dx / length * DIM_ARROW_SIZE,
        float(arrow_tip[1]) + dy / length * DIM_ARROW_SIZE,
    )


def arc_dimension_arrow_tail(target, dimension_points, arrow_tip):
    tail = target_point(target, "arrowhead_tail_point")
    if tail is not None:
        return tail
    if len(dimension_points) >= 2:
        if points_close(arrow_tip, dimension_points[0]):
            return dimension_points[1]
        if points_close(arrow_tip, dimension_points[-1]):
            return dimension_points[-2]
    return outward_arrow_tail_from_dimension(dimension_points, arrow_tip) or dimension_points[-2]


def drawable_dimension_points(dimension_points, arrow_tip, arrow_base):
    if not dimension_points:
        return []
    if points_close(arrow_tip, dimension_points[0]):
        return [arrow_base, *dimension_points[1:]]
    if points_close(arrow_tip, dimension_points[-1]):
        return [*dimension_points[:-1], arrow_base]
    return dimension_points


def arc_text_leader_points(target, radius_point, leader_end):
    if "text_leader_polyline_points" in target:
        return target_polyline_points(target, "text_leader_polyline_points")

    points = target_polyline_points(target, "leader_polyline_points")
    if len(points) >= 3:
        return points[1:]

    return []


def add_arc_short_leader(msp, target, center, radius, angle, text, layer):
    radius_point = arc_radius_point(target, center, radius, angle)
    leader_end = arc_leader_end_point(target, center, radius, angle)
    text_insert = arc_text_insert(target, leader_end, text)
    leader_angle = arc_target_leader_angle(target, radius_point, leader_end)
    text_rotation = arc_target_text_rotation(target, leader_angle)

    dimension_points = arc_dimension_line_points(target, center, radius_point, leader_end)
    arrow_tip = (
        target_point(target, "arrowhead_tip_point")
        or target_point(target, "arrowhead_contact_point")
        or radius_point
    )
    arrow_tail = arc_dimension_arrow_tail(target, dimension_points, arrow_tip)
    arrow_base = add_filled_arrowhead(
        msp,
        arrow_tip,
        arrow_tail,
        scaled_arrow_size(arrow_tip, arrow_tail, DIM_ARROW_SIZE),
        layer,
    )
    add_polyline_segments(
        msp,
        drawable_dimension_points(dimension_points, arrow_tip, arrow_base),
        layer,
    )
    add_polyline_segments(
        msp,
        arc_text_leader_points(target, radius_point, leader_end),
        layer,
    )
    msp.add_text(
        normalize_dxf_text(text),
        dxfattribs={
            "layer": layer,
            "color": ANNOTATION_LAYER_COLOR,
            "insert": text_insert,
            "height": DIM_TEXT_HEIGHT,
            "rotation": text_rotation,
        },
    )
    return True


def add_arc_length_dimension(msp, target, scale):
    center = target_point(target, "dimension_arc_center") or arc_target_center(target)
    radius = target_numeric(target, "dimension_arc_radius")
    start_angle = target_numeric(target, "dimension_arc_start_angle", "start_angle")
    end_angle = target_numeric(target, "dimension_arc_end_angle", "end_angle")
    if center is None or radius is None or start_angle is None or end_angle is None:
        print(f"警告: {target.get('id', '<unknown>')} 缺少弧长尺寸弧参数，已跳过。")
        return False

    layer = target.get("dimension_layer", ARC_DIMENSION_LAYER)
    start_inner = target_point(target, "extension_start_inner")
    start_outer = target_point(target, "extension_start_outer")
    end_inner = target_point(target, "extension_end_inner")
    end_outer = target_point(target, "extension_end_outer")
    for inner, outer in ((start_inner, start_outer), (end_inner, end_outer)):
        if inner is not None and outer is not None:
            msp.add_line(
                inner,
                outer,
                dxfattribs={"layer": layer, "color": ANNOTATION_LAYER_COLOR},
            )

    msp.add_arc(
        center=center,
        radius=float(radius),
        start_angle=float(start_angle),
        end_angle=float(end_angle),
        dxfattribs={"layer": layer, "color": ANNOTATION_LAYER_COLOR},
    )

    start_tip = polar_point(center, radius, start_angle)
    start_tail = polar_point(center, radius, float(start_angle) + 5.0)
    end_tip = polar_point(center, radius, end_angle)
    end_tail = polar_point(center, radius, float(end_angle) - 5.0)
    add_filled_arrowhead(msp, start_tip, start_tail, DIM_ARROW_SIZE, layer)
    add_filled_arrowhead(msp, end_tip, end_tail, DIM_ARROW_SIZE, layer)

    text_insert = target_point(target, "text_insert")
    if text_insert is None:
        mid_angle = (float(start_angle) + ((float(end_angle) - float(start_angle)) % 360.0) / 2.0) % 360.0
        text_insert = polar_point(center, float(radius) + DIM_TEXT_HEIGHT, mid_angle)
    msp.add_text(
        normalize_dxf_text(arc_target_text(target, scale)),
        dxfattribs={
            "layer": layer,
            "color": ANNOTATION_LAYER_COLOR,
            "insert": text_insert,
            "height": DIM_TEXT_HEIGHT,
            "rotation": 0.0,
        },
    )
    return True


def add_arc_corner_to_top_dimension(msp, target, scale):
    if target.get("selected_for_annotation") is False:
        return False

    p1 = target_point(target, "measurement_start_point")
    p2 = target_point(target, "measurement_end_point")
    if p1 is None:
        p1 = target_point(target, "virtual_corner_point")
    if p2 is None and p1 is not None and target.get("top_baseline_y") is not None:
        p2 = (p1[0], float(target["top_baseline_y"]))

    if p1 is None or p2 is None:
        print(f"警告: {target.get('id', '<unknown>')} 缺少大弧交点或顶部基准点，已跳过。")
        return False
    if abs(float(p2[1]) - float(p1[1])) <= 1e-9:
        print(f"警告: {target.get('id', '<unknown>')} 大弧交点到顶部基准线距离为 0，已跳过。")
        return False

    dim = msp.add_linear_dim(
        base=target_dimension_base_point(target, p1, p2),
        p1=p1,
        p2=p2,
        angle=float(target.get("linear_dimension_angle", 90.0)),
        text=normalize_dxf_text(line_target_text(target, scale)),
        dxfattribs={"layer": target.get("dimension_layer", ARC_DIMENSION_LAYER)},
        override={
            "dimtxt": DIM_TEXT_HEIGHT,
            "dimasz": DIM_ARROW_SIZE,
        },
    )
    dim.render()
    return True


def add_arc_annotation_target(msp, target, scale):
    if target.get("selected_for_annotation") is False:
        return False

    mode = normalized_dimension_mode(target)
    if mode == "ARC_LENGTH":
        return add_arc_length_dimension(msp, target, scale)
    if mode == "ARC_CORNER_TO_TOP":
        return add_arc_corner_to_top_dimension(msp, target, scale)

    center = arc_target_center(target)
    radius = arc_target_radius(target)
    if center is None or radius is None:
        print(f"警告: {target.get('id', '<unknown>')} 缺少弧心或半径，已跳过。")
        return False
    if float(radius) <= 1e-9:
        print(f"警告: {target.get('id', '<unknown>')} 弧半径为 0，已跳过。")
        return False

    angle = arc_target_angle(target)
    text = arc_target_text(target, scale)
    layer = target.get("dimension_layer", ARC_DIMENSION_LAYER)

    return add_arc_short_leader(msp, target, center, radius, angle, text, layer)


def add_arc_annotation_targets(doc, annotation_targets, scale):
    msp = doc.modelspace()
    setup_layers(doc)

    dimension_count = 0
    for target in annotation_targets:
        mode = normalized_dimension_mode(target)
        if mode not in ARC_DIMENSION_MODES:
            continue
        if add_arc_annotation_target(msp, target, scale):
            dimension_count += 1

    return dimension_count


def save_annotation_json(annotation_data, output_path):
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(annotation_data, file, ensure_ascii=False, indent=4)


def format_json_input_display(resolved_json_inputs):
    if len(resolved_json_inputs) == 1:
        return resolved_json_inputs[0]
    return ", ".join(resolved_json_inputs)


def count_targets_by_modes(annotation_targets, modes):
    return sum(
        1
        for target in annotation_targets
        if normalized_dimension_mode(target) in modes
    )


def json_annotations_to_dxf(
    json_input,
    dxf_input=None,
    dxf_output=DEFAULT_DXF_OUTPUT,
    scale=DEFAULT_SCALE,
    merged_output=None,
):
    if scale <= 0:
        raise ValueError("比例尺 --scale 必须大于 0。")

    annotation_data, resolved_json_inputs = load_annotation_inputs(json_input)
    annotations = annotation_data.get("annotations", [])
    annotation_targets = annotation_data.get("annotation_targets", [])
    if not isinstance(annotations, list):
        raise ValueError("输入 JSON 中的 annotations 必须是列表。")
    if not isinstance(annotation_targets, list):
        raise ValueError("输入 JSON 中的 annotation_targets 必须是列表。")
    annotations = unique_annotation_dimensions(annotations)
    annotation_targets = unique_annotation_targets(annotation_targets)

    dxf_input = dxf_input or source_dxf_from_metadata(annotation_data)
    doc = ezdxf.readfile(dxf_input)
    part_bbox = part_bbox_from_data(annotation_data, doc)
    arranged_annotations, arranged_annotation_targets, dimension_layout, lane_counts = (
        layout_annotations_and_targets(annotations, annotation_targets, part_bbox)
    )

    if merged_output:
        arranged_annotation_data = copy.deepcopy(annotation_data)
        arranged_annotation_data["annotations"] = arranged_annotations
        arranged_annotation_data["annotation_targets"] = arranged_annotation_targets
        save_annotation_json(arranged_annotation_data, merged_output)

    dimension_count, callout_count = add_hole_annotations(
        doc,
        arranged_annotations,
        part_bbox,
        scale,
        dimension_layout=dimension_layout,
        lane_counts=lane_counts,
    )
    line_dimension_count = add_line_annotation_targets(
        doc,
        arranged_annotation_targets,
        scale,
        part_bbox,
        arrange=False,
    )
    arc_dimension_count = add_arc_annotation_targets(
        doc,
        arranged_annotation_targets,
        scale,
    )

    os.makedirs(os.path.dirname(dxf_output) or ".", exist_ok=True)
    doc.saveas(dxf_output)

    print(f"JSON 输入: {format_json_input_display(resolved_json_inputs)}")
    if merged_output:
        print(f"合并 JSON 输出: {merged_output}")
    print(f"DXF 底图: {dxf_input}")
    print(f"DXF 输出: {dxf_output}")
    print(f"标注比例尺: {scale}")
    print(f"孔标注: {len(annotations)} 个，尺寸: {dimension_count} 个，孔径说明: {callout_count} 个")
    print(
        "线段标注目标: "
        f"{count_targets_by_modes(annotation_targets, LINE_DIMENSION_MODES)} 个，" 
        f"尺寸: {line_dimension_count} 个"
    )
    print(
        "弧形标注目标: "
        f"{count_targets_by_modes(annotation_targets, ARC_DIMENSION_MODES)} 个，"
        f"尺寸: {arc_dimension_count} 个"
    )


def parse_args():
    parser = argparse.ArgumentParser(description="将孔/线段/弧形标注 JSON 写回 DXF。")
    parser.add_argument(
        "--input",
        nargs="+",
        default=['../Output/JSON/左支架体其一_h_annotations.json','../Output/JSON/左支架体其一_hole_tolerance_annotations.json', '../Output/JSON/左支架体其一_v_annotations.json', '../Output/JSON/左支架体其一_arc_annotations.json'],
        help="输入标注 JSON 路径，可一次传入多个并在转换前合并。",
    )
    parser.add_argument("--dxf-input", default='../data/DXF/左支架体其一.dxf', help="DXF 底图路径，默认从 JSON metadata 推断。")
    parser.add_argument("--output", default='../Output/DXF/左支架体其一_total_tolerance_annotations.dxf', help="输出 DXF 路径。")
    parser.add_argument("--merged-output", default=None, help="可选：输出合并后的标注 JSON，便于检查。")
    parser.add_argument(
        "--scale",
        type=float,
        default=DEFAULT_SCALE,
        help="标注数值比例尺，只影响尺寸文本和孔径文本，不改变几何、文字大小、箭头或偏移。",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    json_annotations_to_dxf(
        json_input=args.input,
        dxf_input=args.dxf_input,
        dxf_output=args.output,
        scale=args.scale,
        merged_output=args.merged_output,
    )


if __name__ == "__main__":
    main()
