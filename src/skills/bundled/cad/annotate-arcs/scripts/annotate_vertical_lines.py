import argparse
import json
import math
import os
from collections import deque


PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
DEFAULT_INPUT = os.path.join(PROJECT_ROOT, "Output", "JSON", "左支架体其一.json")
DEFAULT_OUTPUT = os.path.join(
    PROJECT_ROOT,
    "Output",
    "JSON",
    "左支架体其一_vertical_line_annotations.json",
)

WHITE_COLOR_NAMES = {"white", "white/black", "aci_7", "7"}
NEVER_SELECT_EFFECTIVE_COLOR_NAMES = {"gray", "grey"}
COLOR_INDEX_KEYS = (
    "effective_aci_color",
    "aci_color",
    "color",
    "layer_aci_color",
)
COLOR_NAME_KEYS = (
    "effective_color_name",
    "color_name",
    "layer_color_name",
)
RGB_KEYS = (
    "effective_true_color_rgb",
    "true_color_rgb",
    "layer_true_color_rgb",
)


def round_float(value, digits=6):
    return round(float(value), digits)


def rounded_point(point, digits=6):
    return [round_float(point[0], digits), round_float(point[1], digits)]


def format_number(value, precision=3):
    number = round(float(value), precision)
    if number.is_integer():
        return str(int(number))
    return f"{number:.{precision}f}".rstrip("0").rstrip(".")


def numeric_value(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def true_color_to_rgb(value):
    if value is None:
        return None
    number = numeric_value(value)
    if number is None:
        return None
    number = int(number)
    return [
        (number >> 16) & 255,
        (number >> 8) & 255,
        number & 255,
    ]


def parse_rgb(value):
    if isinstance(value, (list, tuple)) and len(value) >= 3:
        try:
            return [int(value[0]), int(value[1]), int(value[2])]
        except (TypeError, ValueError):
            return None
    if isinstance(value, str):
        text = value.strip()
        if text.startswith("#") and len(text) == 7:
            try:
                return [
                    int(text[1:3], 16),
                    int(text[3:5], 16),
                    int(text[5:7], 16),
                ]
            except ValueError:
                return None
    return true_color_to_rgb(value)


def rgb_is_white(rgb, threshold=250):
    return rgb is not None and all(int(channel) >= threshold for channel in rgb[:3])


def entity_has_color_field(entity):
    for key in COLOR_INDEX_KEYS + COLOR_NAME_KEYS + RGB_KEYS:
        if key in entity and entity.get(key) is not None:
            return True
    for key in ("effective_true_color", "true_color", "layer_true_color"):
        if key in entity and entity.get(key) is not None:
            return True
    return False


def entity_is_white(entity, allow_missing_color=False):
    effective_color_name = entity.get("effective_color_name")
    if (
        effective_color_name is not None
        and str(effective_color_name).strip().lower() in NEVER_SELECT_EFFECTIVE_COLOR_NAMES
    ):
        return False

    for key in COLOR_INDEX_KEYS:
        value = numeric_value(entity.get(key))
        if value is not None and int(abs(round(value))) == 7:
            return True

    for key in COLOR_NAME_KEYS:
        value = entity.get(key)
        if value is not None and str(value).strip().lower() in WHITE_COLOR_NAMES:
            return True

    for key in RGB_KEYS:
        if rgb_is_white(parse_rgb(entity.get(key))):
            return True

    for key in ("effective_true_color", "true_color", "layer_true_color"):
        if rgb_is_white(true_color_to_rgb(entity.get(key))):
            return True

    return allow_missing_color and not entity_has_color_field(entity)


def normalize_angle(angle):
    return float(angle) % 360.0


def angle_in_ccw_sweep(angle, start_angle, end_angle, tol=1e-9):
    angle = normalize_angle(angle)
    start_angle = normalize_angle(start_angle)
    end_angle = normalize_angle(end_angle)
    if end_angle < start_angle:
        end_angle += 360.0
    if angle < start_angle:
        angle += 360.0
    return start_angle - tol <= angle <= end_angle + tol


def arc_points(center, radius, start_angle, end_angle):
    angles = [normalize_angle(start_angle), normalize_angle(end_angle)]
    for cardinal in (0.0, 90.0, 180.0, 270.0):
        if angle_in_ccw_sweep(cardinal, start_angle, end_angle):
            angles.append(cardinal)

    points = []
    cx, cy = center
    for angle in angles:
        radians = math.radians(angle)
        points.append([cx + radius * math.cos(radians), cy + radius * math.sin(radians)])
    return points


def entity_points_for_bbox(entity):
    entity_type = entity.get("type", "").upper()
    if entity_type == "LINE":
        return [entity["start_point"], entity["end_point"]]
    if entity_type == "CIRCLE":
        cx, cy = entity["center"]
        radius = float(entity["radius"])
        return [[cx - radius, cy - radius], [cx + radius, cy + radius]]
    if entity_type == "ARC":
        return arc_points(
            entity["center"],
            float(entity["radius"]),
            float(entity.get("start_angle", 0.0)),
            float(entity.get("end_angle", 360.0)),
        )
    if entity_type == "LWPOLYLINE":
        return entity.get("vertices", [])
    if "insert" in entity:
        return [entity["insert"]]
    return []


def bbox_from_points(points):
    if not points:
        return None
    xs = [float(point[0]) for point in points]
    ys = [float(point[1]) for point in points]
    return {
        "min_x": min(xs),
        "max_x": max(xs),
        "min_y": min(ys),
        "max_y": max(ys),
    }


def merge_bbox(target, bbox):
    if bbox is None:
        return target
    if target is None:
        return dict(bbox)
    target["min_x"] = min(target["min_x"], bbox["min_x"])
    target["max_x"] = max(target["max_x"], bbox["max_x"])
    target["min_y"] = min(target["min_y"], bbox["min_y"])
    target["max_y"] = max(target["max_y"], bbox["max_y"])
    return target


def enrich_bbox(bbox):
    if bbox is None:
        return None
    width = bbox["max_x"] - bbox["min_x"]
    height = bbox["max_y"] - bbox["min_y"]
    return {
        "min_x": round_float(bbox["min_x"]),
        "max_x": round_float(bbox["max_x"]),
        "min_y": round_float(bbox["min_y"]),
        "max_y": round_float(bbox["max_y"]),
        "width": round_float(width),
        "height": round_float(height),
        "center": rounded_point(
            [
                (bbox["min_x"] + bbox["max_x"]) / 2.0,
                (bbox["min_y"] + bbox["max_y"]) / 2.0,
            ]
        ),
    }


def collect_entities(cad_data):
    if isinstance(cad_data.get("entities"), list):
        return cad_data["entities"]

    collections = cad_data.get("collections", {})
    entities = []
    seen_ids = set()

    def add_entity(entity):
        if not isinstance(entity, dict) or "type" not in entity:
            return
        entity_id = entity.get("id")
        if entity_id is not None and entity_id in seen_ids:
            return
        if entity_id is not None:
            seen_ids.add(entity_id)
        entities.append(entity)

    for value in collections.values():
        if isinstance(value, list):
            for item in value:
                add_entity(item)
                for source_entity in item.get("source_entities", []):
                    add_entity(source_entity)

    return entities


def part_bbox_from_entities(entities):
    bbox = None
    for entity in entities:
        bbox = merge_bbox(bbox, bbox_from_points(entity_points_for_bbox(entity)))
    return enrich_bbox(bbox)


def line_length(start, end):
    return math.hypot(float(end[0]) - float(start[0]), float(end[1]) - float(start[1]))


def line_to_vertical_feature(entity, vertical_tol, min_line_length, allow_missing_color):
    if entity.get("type", "").upper() != "LINE":
        return None
    if not entity_is_white(entity, allow_missing_color=allow_missing_color):
        return None

    start = entity.get("start_point")
    end = entity.get("end_point")
    if not start or not end or len(start) < 2 or len(end) < 2:
        return None

    x1, y1 = float(start[0]), float(start[1])
    x2, y2 = float(end[0]), float(end[1])
    if abs(x1 - x2) > vertical_tol:
        return None

    length = line_length(start, end)
    if length <= min_line_length:
        return None

    y_min = min(y1, y2)
    y_max = max(y1, y2)
    x = (x1 + x2) / 2.0
    return {
        "id": entity.get("id"),
        "type": "LINE",
        "layer": entity.get("layer"),
        "x": round_float(x),
        "y_min": round_float(y_min),
        "y_max": round_float(y_max),
        "length": round_float(length),
        "start_point": rounded_point(start),
        "end_point": rounded_point(end),
        "bbox": {
            "min_x": round_float(min(x1, x2)),
            "max_x": round_float(max(x1, x2)),
            "min_y": round_float(y_min),
            "max_y": round_float(y_max),
        },
        "color": entity.get("color"),
        "aci_color": entity.get("aci_color"),
        "effective_aci_color": entity.get("effective_aci_color"),
        "effective_color_name": entity.get("effective_color_name"),
        "color_source": entity.get("color_source"),
    }


def line_endpoints(line):
    return [line["start_point"], line["end_point"]]


def point_distance(a, b):
    return math.hypot(float(a[0]) - float(b[0]), float(a[1]) - float(b[1]))


def min_endpoint_distance(left, right):
    return min(
        point_distance(left_point, right_point)
        for left_point in line_endpoints(left)
        for right_point in line_endpoints(right)
    )


def interval_gap(left_min, left_max, right_min, right_max):
    return max(0.0, max(left_min, right_min) - min(left_max, right_max))


def connected_components(lines, adjacency):
    components = []
    visited = set()
    for start_index in range(len(lines)):
        if start_index in visited:
            continue
        queue = deque([start_index])
        visited.add(start_index)
        component_indexes = []
        while queue:
            current = queue.popleft()
            component_indexes.append(current)
            for neighbor in adjacency[current]:
                if neighbor in visited:
                    continue
                visited.add(neighbor)
                queue.append(neighbor)
        components.append([lines[index] for index in component_indexes])
    return components


def vertical_lines_are_related(left, right, topology_gap):
    y_gap = interval_gap(
        float(left["y_min"]),
        float(left["y_max"]),
        float(right["y_min"]),
        float(right["y_max"]),
    )
    endpoint_gap = min_endpoint_distance(left, right)
    return y_gap <= topology_gap or endpoint_gap <= topology_gap, y_gap, endpoint_gap


def vertical_line_pair_relation(left, right, same_edge_gap, topology_gap, vertical_tol):
    x_gap = abs(float(left["x"]) - float(right["x"]))
    if x_gap <= vertical_tol or x_gap >= same_edge_gap:
        return None

    is_related, y_gap, endpoint_gap = vertical_lines_are_related(
        left,
        right,
        topology_gap=topology_gap,
    )
    if not is_related:
        return None

    return {
        "source": left.get("id"),
        "target": right.get("id"),
        "x_gap": round_float(x_gap),
        "y_gap": round_float(y_gap),
        "endpoint_gap": round_float(endpoint_gap),
        "relation": "thickness_pair_candidate",
    }


def line_sort_key(line):
    return (
        float(line["x"]),
        float(line["y_min"]),
        float(line["y_max"]),
        str(line.get("id") or ""),
    )


def source_ids_from_lines(lines):
    source_ids = []
    seen_ids = set()
    for line in sorted(lines, key=line_sort_key):
        source_id = line.get("id")
        if source_id is None or source_id in seen_ids:
            continue
        source_ids.append(source_id)
        seen_ids.add(source_id)
    return source_ids


def representative_line(lines):
    if not lines:
        return None
    return max(
        lines,
        key=lambda line: (
            float(line["length"]),
            float(line["y_max"]) - float(line["y_min"]),
            str(line.get("id") or ""),
        ),
    )


def group_lines_by_x(lines, vertical_tol):
    columns = []
    current = None
    for line in sorted(lines, key=line_sort_key):
        x = float(line["x"])
        if current is None or abs(x - current["base_x"]) > vertical_tol:
            current = {
                "index": len(columns),
                "base_x": x,
                "x_values": [x],
                "lines": [line],
            }
            columns.append(current)
            continue
        current["x_values"].append(x)
        current["lines"].append(line)

    for column in columns:
        column["x"] = sum(column["x_values"]) / len(column["x_values"])
        column["lines"].sort(key=line_sort_key)
    return columns


def split_lines_by_y(lines, topology_gap):
    groups = []
    current = []
    current_min_y = None
    current_max_y = None

    for line in sorted(
        lines,
        key=lambda item: (
            float(item["y_min"]),
            float(item["y_max"]),
            float(item["x"]),
        ),
    ):
        y_min = float(line["y_min"])
        y_max = float(line["y_max"])
        if not current:
            current = [line]
            current_min_y = y_min
            current_max_y = y_max
            continue

        if interval_gap(current_min_y, current_max_y, y_min, y_max) <= topology_gap:
            current.append(line)
            current_min_y = min(current_min_y, y_min)
            current_max_y = max(current_max_y, y_max)
            continue

        groups.append(current)
        current = [line]
        current_min_y = y_min
        current_max_y = y_max

    if current:
        groups.append(current)
    return groups


def collect_related_column_lines(left_column, right_column, same_edge_gap, topology_gap, vertical_tol):
    left_related = {}
    right_related = {}
    best_y_gap = None
    best_endpoint_gap = None

    for left in left_column["lines"]:
        for right in right_column["lines"]:
            relation = vertical_line_pair_relation(
                left,
                right,
                same_edge_gap=same_edge_gap,
                topology_gap=topology_gap,
                vertical_tol=vertical_tol,
            )
            if relation is None:
                continue
            left_related[id(left)] = left
            right_related[id(right)] = right
            y_gap = relation["y_gap"]
            endpoint_gap = relation["endpoint_gap"]
            best_y_gap = y_gap if best_y_gap is None else min(best_y_gap, y_gap)
            best_endpoint_gap = (
                endpoint_gap
                if best_endpoint_gap is None
                else min(best_endpoint_gap, endpoint_gap)
            )

    if not left_related or not right_related:
        return None
    return {
        "left_lines": list(left_related.values()),
        "right_lines": list(right_related.values()),
        "y_gap": best_y_gap,
        "endpoint_gap": best_endpoint_gap,
    }


def expand_column_lines_by_y(seed_lines, column_lines, topology_gap):
    seed_ids = {id(line) for line in seed_lines}
    expanded = []
    for group in split_lines_by_y(column_lines, topology_gap=topology_gap):
        if any(id(line) in seed_ids for line in group):
            expanded.extend(group)
    return expanded


def choose_center_side_column(left_column, right_column, part_center_x):
    left_distance = abs(float(left_column["x"]) - part_center_x)
    right_distance = abs(float(right_column["x"]) - part_center_x)
    if left_distance < right_distance:
        return left_column, right_column
    if right_distance < left_distance:
        return right_column, left_column

    left_length = sum(float(line["length"]) for line in left_column["lines"])
    right_length = sum(float(line["length"]) for line in right_column["lines"])
    if left_length >= right_length:
        return left_column, right_column
    return right_column, left_column


def build_column_pair_candidates(columns, part_center_x, same_edge_gap, topology_gap, vertical_tol):
    candidates = []
    if same_edge_gap <= vertical_tol:
        return candidates

    for left_index, left_column in enumerate(columns):
        for right_column in columns[left_index + 1 :]:
            x_gap = abs(float(right_column["x"]) - float(left_column["x"]))
            if x_gap >= same_edge_gap:
                break
            if x_gap <= vertical_tol:
                continue

            related = collect_related_column_lines(
                left_column,
                right_column,
                same_edge_gap=same_edge_gap,
                topology_gap=topology_gap,
                vertical_tol=vertical_tol,
            )
            if related is None:
                continue

            selected_column, paired_column = choose_center_side_column(
                left_column,
                right_column,
                part_center_x=part_center_x,
            )
            selected_lines = (
                related["left_lines"]
                if selected_column is left_column
                else related["right_lines"]
            )
            paired_lines = (
                related["right_lines"]
                if selected_column is left_column
                else related["left_lines"]
            )
            selected_lines = expand_column_lines_by_y(
                selected_lines,
                selected_column["lines"],
                topology_gap=topology_gap,
            )
            paired_lines = expand_column_lines_by_y(
                paired_lines,
                paired_column["lines"],
                topology_gap=topology_gap,
            )
            candidates.append(
                {
                    "left_column": left_column,
                    "right_column": right_column,
                    "selected_column": selected_column,
                    "paired_column": paired_column,
                    "selected_lines": selected_lines,
                    "paired_lines": paired_lines,
                    "thickness": x_gap,
                    "y_gap": related["y_gap"],
                    "endpoint_gap": related["endpoint_gap"],
                }
            )

    candidates.sort(
        key=lambda candidate: (
            abs(float(candidate["selected_column"]["x"]) - part_center_x),
            float(candidate["thickness"]),
            min(float(candidate["left_column"]["x"]), float(candidate["right_column"]["x"])),
        )
    )
    return candidates


def build_edge_component(selected_lines, paired_lines, part_center_x, selection_rule):
    component_lines = selected_lines + paired_lines
    selected = representative_line(selected_lines) or representative_line(component_lines)
    xs = [float(line["x"]) for line in component_lines]
    edge_lines = selected_lines or component_lines
    y_mins = [float(line["y_min"]) for line in edge_lines]
    y_maxs = [float(line["y_max"]) for line in edge_lines]
    component_y_mins = [float(line["y_min"]) for line in component_lines]
    component_y_maxs = [float(line["y_max"]) for line in component_lines]
    selected_x = float(selected["x"]) if selected else min(xs)
    paired_x_values = [float(line["x"]) for line in paired_lines]
    paired_x = None
    if paired_x_values:
        paired_x = sum(paired_x_values) / len(paired_x_values)

    selected_source_ids = source_ids_from_lines(selected_lines)
    paired_source_ids = source_ids_from_lines(paired_lines)
    selected_side = None
    if paired_x is not None:
        selected_side = "right" if selected_x >= paired_x else "left"
    elif selected_x >= part_center_x:
        selected_side = "right"
    else:
        selected_side = "left"

    return {
        "type": "vertical_edge_component",
        "x": round_float(selected_x),
        "x_min": round_float(min(xs)),
        "x_max": round_float(max(xs)),
        "y_min": round_float(min(y_mins)),
        "y_max": round_float(max(y_maxs)),
        "component_y_min": round_float(min(component_y_mins)),
        "component_y_max": round_float(max(component_y_maxs)),
        "thickness": round_float(max(xs) - min(xs)),
        "line_count": len(component_lines),
        "outer_source_id": selected.get("id") if selected else None,
        "selected_source_id": selected.get("id") if selected else None,
        "selected_source_ids": selected_source_ids,
        "paired_source_ids": paired_source_ids,
        "source_ids": source_ids_from_lines(component_lines),
        "outer_selection": selected_side,
        "selection_rule": selection_rule,
        "center_distance": round_float(abs(selected_x - part_center_x)),
        "paired_x": round_float(paired_x) if paired_x is not None else None,
    }


def thickness_relation_from_edge(edge):
    return {
        "edge_id": edge["id"],
        "selected_source_ids": edge.get("selected_source_ids", []),
        "paired_source_ids": edge.get("paired_source_ids", []),
        "selected_x": edge["x"],
        "paired_x": edge.get("paired_x"),
        "thickness": edge["thickness"],
        "y_min": edge["y_min"],
        "y_max": edge["y_max"],
        "selection_rule": edge.get("selection_rule"),
        "relation": "thickness_pair_selected_by_center",
    }


def build_edge_components(lines, part_bbox, same_edge_gap, topology_gap, vertical_tol):
    part_center_x = part_bbox["center"][0] if part_bbox else 0.0
    columns = group_lines_by_x(lines, vertical_tol=vertical_tol)
    candidates = build_column_pair_candidates(
        columns,
        part_center_x=part_center_x,
        same_edge_gap=same_edge_gap,
        topology_gap=topology_gap,
        vertical_tol=vertical_tol,
    )

    edge_components = []
    consumed_columns = set()
    consumed_line_ids = set()

    for candidate in candidates:
        left_index = candidate["left_column"]["index"]
        right_index = candidate["right_column"]["index"]
        if left_index in consumed_columns or right_index in consumed_columns:
            continue

        consumed_columns.add(left_index)
        consumed_columns.add(right_index)

        selected_ids = {id(line) for line in candidate["selected_lines"]}
        paired_ids = {id(line) for line in candidate["paired_lines"]}
        related_lines = list(
            {
                id(line): line
                for line in candidate["selected_lines"] + candidate["paired_lines"]
            }.values()
        )

        for group in split_lines_by_y(related_lines, topology_gap=topology_gap):
            selected_group = [line for line in group if id(line) in selected_ids]
            paired_group = [line for line in group if id(line) in paired_ids]
            if not selected_group or not paired_group:
                continue
            edge_components.append(
                build_edge_component(
                    selected_group,
                    paired_group,
                    part_center_x=part_center_x,
                    selection_rule="thickness_pair_closer_to_center",
                )
            )
            consumed_line_ids.update(id(line) for line in group)

    for column in columns:
        remaining_lines = [line for line in column["lines"] if id(line) not in consumed_line_ids]
        for group in split_lines_by_y(remaining_lines, topology_gap=topology_gap):
            edge_components.append(
                build_edge_component(
                    group,
                    [],
                    part_center_x=part_center_x,
                    selection_rule="single_vertical_line",
                )
            )

    edge_components.sort(key=lambda edge: (edge["x"], edge["y_min"], edge["y_max"]))
    for index, edge in enumerate(edge_components, start=1):
        edge["id"] = f"VE{index:03d}"

    thickness_relations = [
        thickness_relation_from_edge(edge)
        for edge in edge_components
        if edge.get("selection_rule") == "thickness_pair_closer_to_center"
    ]
    return edge_components, thickness_relations


def nearest_selected_value(value, selected_values, annotation_value_gap):
    if annotation_value_gap <= 0 or not selected_values:
        return None
    nearest = min(selected_values, key=lambda item: abs(item - value))
    if abs(nearest - value) < annotation_value_gap:
        return nearest
    return None


def compact_edge(edge):
    result = {
        "id": edge["id"],
        "x": edge["x"],
        "from": [edge["x"], edge["y_min"]],
        "to": [edge["x"], edge["y_max"]],
        "source_ids": edge["source_ids"],
        "outer_source_id": edge["outer_source_id"],
        "selected_source_id": edge.get("selected_source_id", edge["outer_source_id"]),
        "thickness": edge["thickness"],
        "selection_rule": edge.get("selection_rule"),
    }
    if edge.get("annotation_x_role"):
        result["annotation_x_role"] = edge["annotation_x_role"]
    return result


def edge_point_at_projection(edge, projection_y):
    y_min = float(edge["y_min"])
    y_max = float(edge["y_max"])
    y = min(max(float(projection_y), y_min), y_max)
    return [round_float(edge["x"]), round_float(y)]


def edge_center_y(edge):
    return (float(edge["y_min"]) + float(edge["y_max"])) / 2.0


def annotation_position_from_selected_edge(selected_edge, part_bbox):
    selected_edge_center_y = edge_center_y(selected_edge)
    part_center_y = None
    annotation_position = "top"

    if part_bbox and part_bbox.get("center") and len(part_bbox["center"]) >= 2:
        part_center_y = float(part_bbox["center"][1])
        if selected_edge_center_y <= part_center_y:
            annotation_position = "bottom"

    return annotation_position, selected_edge_center_y, part_center_y


def build_annotation_target(
    target_index,
    right_edge,
    left_edge,
    part_bbox,
    lane_index,
    base_offset,
    lane_gap,
    strategy,
    selected_edge=None,
):
    value = float(right_edge["x"]) - float(left_edge["x"])
    if value < 0:
        right_edge, left_edge = left_edge, right_edge
        value = -value

    selected_edge = selected_edge or left_edge
    (
        annotation_position,
        selected_edge_center_y,
        part_center_y,
    ) = annotation_position_from_selected_edge(selected_edge, part_bbox)

    if part_bbox:
        lane_offset = float(base_offset) + lane_index * float(lane_gap)
        if annotation_position == "bottom":
            measure_y = float(part_bbox["min_y"]) - lane_offset
            projection_relation = "OUTSIDE_BOTTOM"
        else:
            measure_y = float(part_bbox["max_y"]) + lane_offset
            projection_relation = "OUTSIDE_TOP"
    else:
        measure_y = max(float(right_edge["y_max"]), float(left_edge["y_max"])) + float(base_offset)
        projection_relation = "OUTSIDE_TOP"

    start_x = float(right_edge["x"])
    end_x = float(left_edge["x"])
    start_measure = edge_point_at_projection(right_edge, measure_y)
    end_measure = edge_point_at_projection(left_edge, measure_y)
    dimension_line_start = [round_float(start_x), round_float(measure_y)]
    dimension_line_end = [round_float(end_x), round_float(measure_y)]
    return {
        "id": f"VERTICAL_LINE_DISTANCE_{target_index:03d}",
        "type": "LINE",
        "dimension_mode": "VERTICAL_LINE_DISTANCE",
        "feature_role": "VERTICAL_LINE_DISTANCE",
        "order_strategy": strategy,
        "start_edge_id": right_edge["id"],
        "end_edge_id": left_edge["id"],
        "start_edge": compact_edge(right_edge),
        "end_edge": compact_edge(left_edge),
        "position_reference_edge_id": selected_edge.get("id"),
        "selected_edge_center_y": round_float(selected_edge_center_y),
        "part_center_y": round_float(part_center_y) if part_center_y is not None else None,
        "annotation_position": annotation_position,
        "start_x": round_float(start_x),
        "end_x": round_float(end_x),
        "x_distance": round_float(value),
        "dimension_value": round_float(value),
        "dimension_angle": 0.0,
        "linear_dimension_angle": 0.0,
        "dimension_base_point": rounded_point(
            [
                (start_x + end_x) / 2.0,
                measure_y,
            ]
        ),
        "measurement_start_point": start_measure,
        "measurement_end_point": end_measure,
        "dimension_line_start_point": dimension_line_start,
        "dimension_line_end_point": dimension_line_end,
        "projection_relation": projection_relation,
        "dimension_projection": round_float(measure_y),
        "outside_dimension_projection": round_float(measure_y),
        "source_ids": right_edge["source_ids"] + left_edge["source_ids"],
        "annotation_instruction": format_number(value),
    }


def rejected_candidate(right_edge, left_edge, value, reason, nearest_value=None):
    result = {
        "start_edge_id": right_edge["id"],
        "end_edge_id": left_edge["id"],
        "start_x": right_edge["x"],
        "end_x": left_edge["x"],
        "x_distance": round_float(value),
        "reason": reason,
    }
    if nearest_value is not None:
        result["nearest_selected_dimension_value"] = round_float(nearest_value)
    return result


def edge_right_x(edge):
    values = [float(edge["x"]), float(edge["x_min"]), float(edge["x_max"])]
    if edge.get("paired_x") is not None:
        values.append(float(edge["paired_x"]))
    return max(values)


def edge_left_x(edge):
    values = [float(edge["x"]), float(edge["x_min"]), float(edge["x_max"])]
    if edge.get("paired_x") is not None:
        values.append(float(edge["paired_x"]))
    return min(values)


def edge_at_annotation_x(edge, annotation_x, annotation_role):
    annotated_edge = dict(edge)
    annotated_edge["x"] = round_float(annotation_x)
    annotated_edge["annotation_x_role"] = annotation_role
    if annotation_role in {"rightmost_baseline", "leftmost_outermost"}:
        annotated_edge["y_min"] = edge.get("component_y_min", edge["y_min"])
        annotated_edge["y_max"] = edge.get("component_y_max", edge["y_max"])
    if (
        edge.get("paired_x") is not None
        and abs(float(edge["paired_x"]) - float(annotation_x)) <= 1e-6
        and edge.get("paired_source_ids")
    ):
        annotated_edge["selected_source_ids"] = edge["paired_source_ids"]
        annotated_edge["selected_source_id"] = edge["paired_source_ids"][0]
        annotated_edge["outer_source_id"] = edge["paired_source_ids"][0]
    return annotated_edge


def edge_center_distance(edge, part_bbox):
    center_x = part_bbox["center"][0] if part_bbox else 0.0
    return abs(float(edge["x"]) - float(center_x))


def select_annotation_pairs(
    edge_components,
    part_bbox,
    min_dimension,
    annotation_value_gap,
    base_offset,
    lane_gap,
    include_rejected,
):
    if len(edge_components) < 2:
        return [], [], {}

    rejected = []
    rejected_summary = {}
    selected_candidates = []

    def record_rejection(item):
        rejected_summary[item["reason"]] = rejected_summary.get(item["reason"], 0) + 1
        if include_rejected:
            rejected.append(item)

    def make_candidate(right_edge, left_edge, strategy, protected=False):
        return {
            "right_edge": right_edge,
            "left_edge": left_edge,
            "selected_edge": left_edge,
            "value": abs(float(right_edge["x"]) - float(left_edge["x"])),
            "strategy": strategy,
            "protected": protected,
        }

    def reject_candidate(candidate, reason, nearest_value=None):
        record_rejection(
            rejected_candidate(
                candidate["right_edge"],
                candidate["left_edge"],
                candidate["value"],
                reason,
                nearest_value=nearest_value,
            )
        )

    def push_candidate(candidate):
        if candidate["value"] < min_dimension:
            reject_candidate(
                candidate,
                "dimension_value_less_than_minimum",
            )
            return False

        while selected_candidates:
            previous = selected_candidates[-1]
            if (
                annotation_value_gap <= 0
                or abs(candidate["value"] - previous["value"]) >= annotation_value_gap
            ):
                break

            if previous["protected"]:
                reject_candidate(
                    candidate,
                    "near_duplicate_of_outermost_annotation",
                    nearest_value=previous["value"],
                )
                return False

            candidate_center_distance = edge_center_distance(
                candidate["left_edge"],
                part_bbox,
            )
            previous_center_distance = edge_center_distance(
                previous["left_edge"],
                part_bbox,
            )
            if candidate_center_distance >= previous_center_distance:
                reject_candidate(
                    candidate,
                    "near_duplicate_farther_from_center",
                    nearest_value=previous["value"],
                )
                return False

            replaced = selected_candidates.pop()
            record_rejection(
                rejected_candidate(
                    replaced["right_edge"],
                    replaced["left_edge"],
                    replaced["value"],
                    "near_duplicate_replaced_by_center_priority",
                    nearest_value=candidate["value"],
                )
            )

        selected_candidates.append(candidate)
        return True

    by_x_ascending = sorted(edge_components, key=edge_left_x)
    leftmost = by_x_ascending[0]
    rightmost = max(edge_components, key=edge_right_x)
    baseline_edge = edge_at_annotation_x(
        rightmost,
        edge_right_x(rightmost),
        "rightmost_baseline",
    )
    outermost_left_edge = edge_at_annotation_x(
        leftmost,
        edge_left_x(leftmost),
        "leftmost_outermost",
    )
    push_candidate(
        make_candidate(
            baseline_edge,
            outermost_left_edge,
            "rightmost_to_leftmost_first",
            protected=True,
        )
    )

    # Keep the x-maximum edge fixed as the baseline; only the matched left edge changes.
    for left_edge in reversed(
        [
            edge
            for edge in by_x_ascending
            if edge is not rightmost and edge is not leftmost
        ]
    ):
        push_candidate(
            make_candidate(
                baseline_edge,
                left_edge,
                "fixed_rightmost_baseline",
            )
        )

    selected_targets = [
        build_annotation_target(
            target_index,
            candidate["right_edge"],
            candidate["left_edge"],
            part_bbox=part_bbox,
            lane_index=target_index - 1,
            base_offset=base_offset,
            lane_gap=lane_gap,
            strategy=candidate["strategy"],
            selected_edge=candidate["selected_edge"],
        )
        for target_index, candidate in enumerate(selected_candidates, start=1)
    ]

    return selected_targets, rejected, rejected_summary


def build_vertical_line_annotations(
    cad_data,
    vertical_tol,
    same_edge_gap,
    topology_gap,
    min_dimension,
    annotation_value_gap,
    min_line_length,
    base_offset,
    lane_gap,
    allow_missing_color,
    include_rejected,
):
    entities = collect_entities(cad_data)
    part_bbox = part_bbox_from_entities(entities)
    input_has_color_fields = any(entity_has_color_field(entity) for entity in entities)
    effective_allow_missing_color = allow_missing_color

    line_entities = [
        entity
        for entity in entities
        if entity.get("type", "").upper() == "LINE"
    ]
    vertical_line_entities = []
    white_vertical_lines = []
    for entity in line_entities:
        line = line_to_vertical_feature(
            entity,
            vertical_tol=vertical_tol,
            min_line_length=min_line_length,
            allow_missing_color=effective_allow_missing_color,
        )
        if line is not None:
            vertical_line_entities.append(entity)
            white_vertical_lines.append(line)

    edge_components, thickness_relations = build_edge_components(
        white_vertical_lines,
        part_bbox=part_bbox,
        same_edge_gap=same_edge_gap,
        topology_gap=topology_gap,
        vertical_tol=vertical_tol,
    )
    annotation_targets, rejected, rejected_summary = select_annotation_pairs(
        edge_components,
        part_bbox=part_bbox,
        min_dimension=min_dimension,
        annotation_value_gap=annotation_value_gap,
        base_offset=base_offset,
        lane_gap=lane_gap,
        include_rejected=include_rejected,
    )

    return {
        "metadata": {
            "source_metadata": cad_data.get("metadata", {}),
            "source_summary": cad_data.get("summary", {}),
            "processor": os.path.basename(__file__),
            "parameters": {
                "vertical_tol": vertical_tol,
                "same_edge_gap": same_edge_gap,
                "topology_gap": topology_gap,
                "min_dimension": min_dimension,
                "annotation_value_gap": annotation_value_gap,
                "min_line_length": min_line_length,
                "base_offset": base_offset,
                "lane_gap": lane_gap,
                "allow_missing_color": allow_missing_color,
                "input_has_color_fields": input_has_color_fields,
                "missing_color_fallback_used": effective_allow_missing_color,
                "include_rejected": include_rejected,
                "edge_selection_strategy": "rule_based_thickness_pairs_closer_to_center",
                "annotation_pair_strategy": (
                    "fixed_rightmost_baseline_with_center_priority_stack"
                ),
            },
        },
        "summary": {
            "total_entity_count": len(entities),
            "line_entity_count": len(line_entities),
            "vertical_line_entity_count": len(vertical_line_entities),
            "white_vertical_line_count": len(white_vertical_lines),
            "same_edge_component_count": len(edge_components),
            "thickness_pair_count": len(thickness_relations),
            "annotation_target_count": len(annotation_targets),
            "rejected_candidate_count": sum(rejected_summary.values()),
            "rejected_summary": rejected_summary,
        },
        "part": {
            "bbox": part_bbox,
        },
        "collections": {
            "white_vertical_lines": white_vertical_lines,
            "same_edge_components": edge_components,
            "thickness_pair_relations": thickness_relations,
        },
        "vertical_line_topology": {
            "strategy": "rule_based_thickness_pairs_closer_to_center",
            "edges": thickness_relations,
        },
        "annotation_targets": annotation_targets,
        "rejected_candidates": rejected if include_rejected else [],
    }


def parse_args():
    parser = argparse.ArgumentParser(
        description=(
            "Create vertical line distance annotation targets from white vertical "
            "LINE entities in parsed CAD JSON."
        )
    )
    parser.add_argument("--input", default='../Output/JSON/26-1.json', help="Input parsed CAD JSON path.")
    parser.add_argument("--output", default='../Output/JSON/26-1_v_annotations.json', help="Output annotation target JSON path.")
    parser.add_argument("--vertical-tol", type=float, default=1e-6, help="X tolerance for vertical LINE detection.")
    parser.add_argument(
        "--same-edge-gap",
        type=float,
        default=1.0,
        help="Maximum x distance treated as a thickness between two vertical line columns.",
    )
    parser.add_argument(
        "--topology-gap",
        type=float,
        default=1.0,
        help="Y interval or endpoint gap used when validating direct thickness pairs.",
    )
    parser.add_argument(
        "--min-dimension",
        type=float,
        default=5.0,
        help="Pairs with x distance less than this value are not annotated.",
    )
    parser.add_argument(
        "--annotation-value-gap",
        type=float,
        default=1.0,
        help=(
            "When adjacent fixed-baseline annotation values differ by less than "
            "this value, keep the matched edge closer to the part center."
        ),
    )
    parser.add_argument("--min-line-length", type=float, default=0.0, help="Minimum source vertical line length.")
    parser.add_argument("--base-offset", type=float, default=5.0, help="First dimension projection offset above the part bbox.")
    parser.add_argument("--lane-gap", type=float, default=5.0, help="Projection gap between generated dimension lanes.")
    parser.add_argument(
        "--allow-missing-color",
        action="store_true",
        help="Treat lines without any color fields as white for legacy JSON inputs.",
    )
    parser.add_argument(
        "--include-rejected",
        action="store_true",
        help="Write rejected candidate pairs and reasons to the output JSON.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    with open(args.input, "r", encoding="utf-8") as file:
        cad_data = json.load(file)

    annotation_data = build_vertical_line_annotations(
        cad_data,
        vertical_tol=args.vertical_tol,
        same_edge_gap=args.same_edge_gap,
        topology_gap=args.topology_gap,
        min_dimension=args.min_dimension,
        annotation_value_gap=args.annotation_value_gap,
        min_line_length=args.min_line_length,
        base_offset=args.base_offset,
        lane_gap=args.lane_gap,
        allow_missing_color=args.allow_missing_color,
        include_rejected=args.include_rejected,
    )

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as file:
        json.dump(annotation_data, file, ensure_ascii=False, indent=4)

    summary = annotation_data["summary"]
    print(f"Input JSON: {args.input}")
    print(f"Output JSON: {args.output}")
    print(
        "Vertical white lines: "
        f"{summary['white_vertical_line_count']} -> "
        f"edge components: {summary['same_edge_component_count']} -> "
        f"annotation targets: {summary['annotation_target_count']}"
    )


if __name__ == "__main__":
    main()
