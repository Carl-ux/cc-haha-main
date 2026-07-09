import argparse
import json
import math
import os

from parse_cad import extract_geometry_and_topology


PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
DEFAULT_INPUT = os.path.join(PROJECT_ROOT, "Output", "JSON", "左支架体其一.json")
DEFAULT_OUTPUT = os.path.join(PROJECT_ROOT, "Output", "JSON", "line_pair_annotations.json")


def round_float(value, digits=6):
    return round(float(value), digits)


def rounded_point(point, digits=6):
    return [round_float(point[0], digits), round_float(point[1], digits)]


def point_add(a, b):
    return (float(a[0]) + float(b[0]), float(a[1]) + float(b[1]))


def point_sub(a, b):
    return (float(a[0]) - float(b[0]), float(a[1]) - float(b[1]))


def point_scale(point, scale):
    return (float(point[0]) * float(scale), float(point[1]) * float(scale))


def dot(a, b):
    return float(a[0]) * float(b[0]) + float(a[1]) * float(b[1])


def cross(a, b):
    return float(a[0]) * float(b[1]) - float(a[1]) * float(b[0])


def distance(a, b):
    return math.hypot(float(a[0]) - float(b[0]), float(a[1]) - float(b[1]))


def vector_length(vector):
    return math.hypot(float(vector[0]), float(vector[1]))


def unit_vector(vector):
    length = vector_length(vector)
    if length <= 1e-12:
        raise ValueError("Line length is zero.")
    return (float(vector[0]) / length, float(vector[1]) / length)


def format_number(value, precision=3):
    number = round(float(value), precision)
    if number.is_integer():
        return str(int(number))
    return f"{number:.{precision}f}".rstrip("0").rstrip(".")


def normalize_angle_delta(angle):
    angle = abs(float(angle)) % 180.0
    if angle > 90.0:
        angle = 180.0 - angle
    return angle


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

    cx, cy = center
    points = []
    for angle in angles:
        radians = math.radians(angle)
        points.append([cx + radius * math.cos(radians), cy + radius * math.sin(radians)])
    return points


def load_cad_data(input_path):
    _, extension = os.path.splitext(input_path.lower())
    if extension == ".dxf":
        cad_data = extract_geometry_and_topology(input_path)
        if cad_data is None:
            raise ValueError(f"Failed to parse DXF: {input_path}")
        return cad_data, input_path

    with open(input_path, "r", encoding="utf-8") as file:
        return json.load(file), None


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


def part_bbox_from_entities(entities):
    points = []
    for entity in entities:
        points.extend(entity_points_for_bbox(entity))
    if not points:
        return None

    xs = [float(point[0]) for point in points]
    ys = [float(point[1]) for point in points]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    return {
        "min_x": round_float(min_x),
        "max_x": round_float(max_x),
        "min_y": round_float(min_y),
        "max_y": round_float(max_y),
        "width": round_float(max_x - min_x),
        "height": round_float(max_y - min_y),
        "center": rounded_point([(min_x + max_x) / 2.0, (min_y + max_y) / 2.0]),
    }


def find_line_entity(entities, line_id):
    line_id = str(line_id)
    for entity in entities:
        if str(entity.get("id")) == line_id and entity.get("type", "").upper() == "LINE":
            return entity
    raise ValueError(f"未找到 LINE 图元 ID: {line_id}")


def build_line_feature(entity):
    start = tuple(float(value) for value in entity["start_point"][:2])
    end = tuple(float(value) for value in entity["end_point"][:2])
    vector = point_sub(end, start)
    length = vector_length(vector)
    if length <= 1e-12:
        raise ValueError(f"LINE {entity.get('id')} length is zero.")
    unit = unit_vector(vector)
    angle = math.degrees(math.atan2(unit[1], unit[0]))
    return {
        "id": str(entity.get("id")),
        "type": "LINE",
        "layer": entity.get("layer"),
        "start_point": rounded_point(start),
        "end_point": rounded_point(end),
        "midpoint": rounded_point([(start[0] + end[0]) / 2.0, (start[1] + end[1]) / 2.0]),
        "vector": rounded_point(vector),
        "unit_vector": rounded_point(unit),
        "length": round_float(length),
        "angle_degrees": round_float(angle),
        "bbox": {
            "min_x": round_float(min(start[0], end[0])),
            "max_x": round_float(max(start[0], end[0])),
            "min_y": round_float(min(start[1], end[1])),
            "max_y": round_float(max(start[1], end[1])),
        },
    }


def point_on_segment(point, segment_start, segment_end, tol):
    segment = point_sub(segment_end, segment_start)
    rel = point_sub(point, segment_start)
    if abs(cross(segment, rel)) > tol * max(1.0, vector_length(segment)):
        return False
    return -tol <= dot(rel, segment) <= dot(segment, segment) + tol


def closest_point_on_segment(point, segment_start, segment_end):
    segment = point_sub(segment_end, segment_start)
    length_sq = dot(segment, segment)
    if length_sq <= 1e-12:
        return segment_start
    t = max(0.0, min(1.0, dot(point_sub(point, segment_start), segment) / length_sq))
    return point_add(segment_start, point_scale(segment, t))


def closest_points_between_segments(a0, a1, b0, b1, tol):
    r = point_sub(a1, a0)
    s = point_sub(b1, b0)
    denominator = cross(r, s)
    qp = point_sub(b0, a0)

    if abs(denominator) > tol:
        t = cross(qp, s) / denominator
        u = cross(qp, r) / denominator
        if -tol <= t <= 1.0 + tol and -tol <= u <= 1.0 + tol:
            t = max(0.0, min(1.0, t))
            intersection = point_add(a0, point_scale(r, t))
            return intersection, intersection, 0.0

    candidates = []
    for point in (a0, a1):
        projection = closest_point_on_segment(point, b0, b1)
        candidates.append((point, projection, distance(point, projection)))
    for point in (b0, b1):
        projection = closest_point_on_segment(point, a0, a1)
        candidates.append((projection, point, distance(projection, point)))
    return min(candidates, key=lambda item: item[2])


def projection_interval(line, origin, axis):
    values = [
        dot(point_sub(line["start_point"], origin), axis),
        dot(point_sub(line["end_point"], origin), axis),
    ]
    return min(values), max(values)


def closest_parallel_measurement(line_a, line_b):
    origin = tuple(line_a["start_point"])
    axis = tuple(line_a["unit_vector"])
    a_min, a_max = projection_interval(line_a, origin, axis)
    b_min, b_max = projection_interval(line_b, origin, axis)
    overlap_min = max(a_min, b_min)
    overlap_max = min(a_max, b_max)

    if overlap_max >= overlap_min:
        projection = (overlap_min + overlap_max) / 2.0
        point_a = point_add(origin, point_scale(axis, projection))
        b_start = tuple(line_b["start_point"])
        b_axis = tuple(line_b["unit_vector"])
        point_b = point_add(b_start, point_scale(b_axis, dot(point_sub(point_a, b_start), b_axis)))
        return point_a, point_b, distance(point_a, point_b), overlap_max - overlap_min

    point_a, point_b, closest_distance = closest_points_between_segments(
        tuple(line_a["start_point"]),
        tuple(line_a["end_point"]),
        tuple(line_b["start_point"]),
        tuple(line_b["end_point"]),
        tol=1e-9,
    )
    return point_a, point_b, closest_distance, 0.0


def endpoint_touching(line_a, line_b, tol):
    for left in (line_a["start_point"], line_a["end_point"]):
        for right in (line_b["start_point"], line_b["end_point"]):
            if distance(left, right) <= tol:
                return True
    return False


def analyze_topology(line_a, line_b, parallel_tol, topology_tol):
    unit_a = tuple(line_a["unit_vector"])
    unit_b = tuple(line_b["unit_vector"])
    angle_delta = normalize_angle_delta(line_a["angle_degrees"] - line_b["angle_degrees"])
    parallel = abs(cross(unit_a, unit_b)) <= parallel_tol
    collinear = parallel and abs(cross(unit_a, point_sub(line_b["start_point"], line_a["start_point"]))) <= topology_tol
    touching = endpoint_touching(line_a, line_b, topology_tol)

    if parallel:
        measure_a, measure_b, closest_distance, overlap_length = closest_parallel_measurement(line_a, line_b)
        if collinear and closest_distance <= topology_tol and overlap_length > topology_tol:
            relation = "collinear_overlap"
        elif collinear:
            relation = "collinear_disjoint"
        else:
            relation = "parallel"
        intersects = collinear and closest_distance <= topology_tol and overlap_length > topology_tol
    else:
        measure_a, measure_b, closest_distance = closest_points_between_segments(
            tuple(line_a["start_point"]),
            tuple(line_a["end_point"]),
            tuple(line_b["start_point"]),
            tuple(line_b["end_point"]),
            topology_tol,
        )
        overlap_length = 0.0
        intersects = closest_distance <= topology_tol
        relation = "intersecting" if intersects else "skew_or_separate"

    if touching:
        relation = "endpoint_touching"

    return {
        "relation": relation,
        "parallel": parallel,
        "collinear": collinear,
        "intersects": intersects,
        "endpoint_touching": touching,
        "angle_between_degrees": round_float(angle_delta),
        "projection_overlap_length": round_float(max(0.0, overlap_length)),
        "closest_distance": round_float(closest_distance),
        "measurement_start_point": rounded_point(measure_a),
        "measurement_end_point": rounded_point(measure_b),
    }


def signed_distance_to_base_point(p1, p2, base_point):
    vector = point_sub(p2, p1)
    length = vector_length(vector)
    if length <= 1e-12:
        return 0.0
    normal = (-vector[1] / length, vector[0] / length)
    return dot(point_sub(base_point, p1), normal)


def choose_dimension_placement(measure_a, measure_b, part_bbox, base_offset):
    vector = point_sub(measure_b, measure_a)
    length = vector_length(vector)
    if length <= 1e-12:
        return {
            "dimension_side": "none",
            "dimension_distance": 0.0,
            "dimension_base_point": rounded_point(measure_a),
        }

    mid = ((measure_a[0] + measure_b[0]) / 2.0, (measure_a[1] + measure_b[1]) / 2.0)
    dx, dy = abs(vector[0]), abs(vector[1])

    if part_bbox and dx >= dy:
        center_y = float(part_bbox["center"][1])
        if mid[1] >= center_y:
            side = "top"
            base_point = (mid[0], float(part_bbox["max_y"]) + base_offset)
        else:
            side = "bottom"
            base_point = (mid[0], float(part_bbox["min_y"]) - base_offset)
    elif part_bbox:
        center_x = float(part_bbox["center"][0])
        if mid[0] >= center_x:
            side = "right"
            base_point = (float(part_bbox["max_x"]) + base_offset, mid[1])
        else:
            side = "left"
            base_point = (float(part_bbox["min_x"]) - base_offset, mid[1])
    else:
        normal = (-vector[1] / length, vector[0] / length)
        side = "normal_positive"
        base_point = point_add(mid, point_scale(normal, base_offset))

    return {
        "dimension_side": side,
        "dimension_distance": round_float(signed_distance_to_base_point(measure_a, measure_b, base_point)),
        "dimension_base_point": rounded_point(base_point),
    }


def compact_line(line):
    return {
        "id": line["id"],
        "type": line["type"],
        "layer": line.get("layer"),
        "start_point": line["start_point"],
        "end_point": line["end_point"],
        "length": line["length"],
        "angle_degrees": line["angle_degrees"],
        "bbox": line["bbox"],
    }


def build_annotation_json(cad_data, line_id_a, line_id_b, base_offset, parallel_tol, topology_tol):
    entities = collect_entities(cad_data)
    part_bbox = part_bbox_from_entities(entities)
    entity_a = find_line_entity(entities, line_id_a)
    entity_b = find_line_entity(entities, line_id_b)
    line_a = build_line_feature(entity_a)
    line_b = build_line_feature(entity_b)
    topology = analyze_topology(
        line_a,
        line_b,
        parallel_tol=parallel_tol,
        topology_tol=topology_tol,
    )

    measure_a = tuple(topology["measurement_start_point"])
    measure_b = tuple(topology["measurement_end_point"])
    placement = choose_dimension_placement(measure_a, measure_b, part_bbox, base_offset)
    value = distance(measure_a, measure_b)
    selected_for_annotation = value > topology_tol

    target = {
        "id": "LINE_PAIR_DISTANCE_001",
        "type": "LINE",
        "dimension_mode": "LINE_PAIR_DISTANCE",
        "feature_role": "LINE_PAIR_DISTANCE",
        "line_ids": [line_a["id"], line_b["id"]],
        "line_a": compact_line(line_a),
        "line_b": compact_line(line_b),
        "topology_relation": topology["relation"],
        "measurement_start_point": topology["measurement_start_point"],
        "measurement_end_point": topology["measurement_end_point"],
        "dimension_value": round_float(value),
        "distance": round_float(value),
        "annotation_instruction": format_number(value),
        "selected_for_annotation": selected_for_annotation,
        "suppressed_by": None if selected_for_annotation else "zero_or_touching_distance",
        **placement,
    }

    return {
        "metadata": {
            "source_metadata": cad_data.get("metadata", {}),
            "source_summary": cad_data.get("summary", {}),
            "processor": os.path.basename(__file__),
            "parameters": {
                "line_ids": [str(line_id_a), str(line_id_b)],
                "base_offset": base_offset,
                "parallel_tol": parallel_tol,
                "topology_tol": topology_tol,
            },
        },
        "part": {
            "bbox": part_bbox,
        },
        "line_topology": {
            **topology,
            "line_a": compact_line(line_a),
            "line_b": compact_line(line_b),
        },
        "annotation_targets": [target],
    }


def parse_args():
    parser = argparse.ArgumentParser(
        description="根据两条 LINE 图元 ID 自动生成线距标注 JSON，并可直接写回 DXF。"
    )
    parser.add_argument("--input", default=DEFAULT_INPUT, help="输入 CAD JSON 或 DXF 路径。")
    parser.add_argument("--line-ids", nargs=2, required=False, default=("4EA", "477"), metavar=("LINE_A", "LINE_B"), help="两条 LINE 图元 ID。")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="输出待标注 JSON 路径。")
    parser.add_argument("--base-offset", type=float, default=8.0, help="自动标注线相对外框的偏移距离。")
    parser.add_argument("--parallel-tol", type=float, default=1e-6, help="判断平行关系的叉积容差。")
    parser.add_argument("--topology-tol", type=float, default=1e-6, help="判断相交/接触/零距离的几何容差。")
    parser.add_argument("--dxf-input", default=None, help="DXF 底图路径；输出 DXF 时使用。")
    parser.add_argument("--dxf-output", default=None, help="如果提供，则生成 JSON 后调用 json2dxf 写出 DXF。")
    parser.add_argument("--scale", type=float, default=1.0, help="写 DXF 时的标注文本比例。")
    return parser.parse_args()


def main():
    args = parse_args()
    cad_data, parsed_dxf_input = load_cad_data(args.input)
    annotation_data = build_annotation_json(
        cad_data,
        line_id_a=args.line_ids[0],
        line_id_b=args.line_ids[1],
        base_offset=args.base_offset,
        parallel_tol=args.parallel_tol,
        topology_tol=args.topology_tol,
    )

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as file:
        json.dump(annotation_data, file, ensure_ascii=False, indent=4)

    target = annotation_data["annotation_targets"][0]
    print(f"JSON 输出: {args.output}")
    print(f"拓扑关系: {target['topology_relation']}")
    print(f"标注值: {target['annotation_instruction']}")
    print(f"标注方位: {target['dimension_side']}")

    if args.dxf_output:
        from json2dxf import json_annotations_to_dxf

        dxf_input = args.dxf_input or parsed_dxf_input
        json_annotations_to_dxf(
            json_input=args.output,
            dxf_input=dxf_input,
            dxf_output=args.dxf_output,
            scale=args.scale,
        )


if __name__ == "__main__":
    main()
