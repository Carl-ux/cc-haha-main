import argparse
import json
import math
import os
from copy import deepcopy


PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
DEFAULT_INPUT = os.path.join(PROJECT_ROOT, "Output", "JSON", "左支架体其一.json")
DEFAULT_OUTPUT = os.path.join(PROJECT_ROOT, "Output", "JSON", "左支架体其一_hole_annotations.json")


def point_distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def round_float(value, digits=6):
    if isinstance(value, float):
        return round(value, digits)
    return value


def rounded_point(point, digits=6):
    return [round_float(float(point[0]), digits), round_float(float(point[1]), digits)]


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
        raise ValueError("No geometric entities were found in the input JSON.")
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


def entity_touches_part_bbox(entity_bbox, part_bbox, tol):
    if entity_bbox is None:
        return False
    return (
        abs(entity_bbox["min_x"] - part_bbox["min_x"]) <= tol
        or abs(entity_bbox["max_x"] - part_bbox["max_x"]) <= tol
        or abs(entity_bbox["min_y"] - part_bbox["min_y"]) <= tol
        or abs(entity_bbox["max_y"] - part_bbox["max_y"]) <= tol
    )


def unique_sorted(values, tol):
    unique = []
    for value in sorted(float(item) for item in values):
        if not unique or abs(value - unique[-1]) > tol:
            unique.append(value)
        else:
            unique[-1] = (unique[-1] + value) / 2.0
    return [round_float(value) for value in unique]


def group_concentric_circles(entities, center_tol, radius_tol):
    groups = []
    for entity in entities:
        if entity.get("type", "").upper() != "CIRCLE":
            continue

        center = [float(entity["center"][0]), float(entity["center"][1])]
        radius = float(entity["radius"])
        matched_group = None
        for group in groups:
            if point_distance(center, group["_center_accumulator"]) <= center_tol:
                matched_group = group
                break

        if matched_group is None:
            matched_group = {
                "_center_accumulator": center[:],
                "_center_sum": [0.0, 0.0],
                "_count": 0,
                "_radii": [],
                "entity_ids": [],
                "source_entities": [],
            }
            groups.append(matched_group)

        matched_group["_count"] += 1
        matched_group["_center_sum"][0] += center[0]
        matched_group["_center_sum"][1] += center[1]
        matched_group["_center_accumulator"] = [
            matched_group["_center_sum"][0] / matched_group["_count"],
            matched_group["_center_sum"][1] / matched_group["_count"],
        ]
        matched_group["_radii"].append(radius)
        matched_group["entity_ids"].append(entity.get("id"))
        matched_group["source_entities"].append(deepcopy(entity))

    hole_features = []
    for index, group in enumerate(groups, start=1):
        center = group["_center_accumulator"]
        radii = unique_sorted(group["_radii"], radius_tol)
        min_radius = min(radii) if radii else None
        max_radius = max(radii) if radii else None
        hole_features.append(
            {
                "id": f"hole_{index:03d}",
                "center": rounded_point(center),
                "radii": radii,
                "diameters": [round_float(radius * 2.0) for radius in radii],
                "primary_radius": min_radius,
                "outer_radius": max_radius,
                "concentric_circle_count": len(group["source_entities"]),
                "entity_ids": group["entity_ids"],
                "source_entities": group["source_entities"],
                "selected_for_annotation": True,
                "suppressed_by": None,
            }
        )
    return hole_features


def circular_gap_degrees(angles):
    if not angles:
        return 360.0
    normalized = sorted(normalize_angle(angle) for angle in angles)
    gaps = []
    for current_angle, next_angle in zip(normalized, normalized[1:]):
        gaps.append(next_angle - current_angle)
    gaps.append(normalized[0] + 360.0 - normalized[-1])
    return max(gaps)


def cluster_satellites_by_radius_and_distance(center_hole, holes, radius_tol, distance_tol):
    clusters = []
    center_point = center_hole["center"]
    for hole in holes:
        if hole["id"] == center_hole["id"]:
            continue
        distance = point_distance(center_point, hole["center"])
        if distance <= distance_tol:
            continue
        radius = float(hole["primary_radius"])

        matched = None
        for cluster in clusters:
            if (
                abs(radius - cluster["radius"]) <= radius_tol
                and abs(distance - cluster["distance"]) <= distance_tol
            ):
                matched = cluster
                break

        if matched is None:
            matched = {
                "radius": radius,
                "distance": distance,
                "satellites": [],
            }
            clusters.append(matched)

        matched["satellites"].append(
            {
                "hole": hole,
                "distance": distance,
                "angle": math.degrees(
                    math.atan2(
                        hole["center"][1] - center_point[1],
                        hole["center"][0] - center_point[0],
                    )
                ),
            }
        )

    return clusters


def detect_ring_arrays(holes, radius_tol, distance_tol, min_count, max_angular_gap):
    candidates = []
    for center_hole in holes:
        clusters = cluster_satellites_by_radius_and_distance(
            center_hole, holes, radius_tol, distance_tol
        )
        for cluster in clusters:
            satellites = cluster["satellites"]
            if len(satellites) < min_count:
                continue

            angles = [satellite["angle"] for satellite in satellites]
            angular_gap = circular_gap_degrees(angles)
            if angular_gap > max_angular_gap:
                continue

            distances = [satellite["distance"] for satellite in satellites]
            average_distance = sum(distances) / len(distances)
            radial_deviation = max(abs(distance - average_distance) for distance in distances)

            candidates.append(
                {
                    "center_hole": center_hole,
                    "satellites": satellites,
                    "member_count": len(satellites),
                    "array_radius": average_distance,
                    "radial_deviation": radial_deviation,
                    "satellite_radius": cluster["radius"],
                    "max_angular_gap": angular_gap,
                }
            )

    candidates.sort(
        key=lambda item: (
            -item["member_count"],
            item["radial_deviation"],
            item["max_angular_gap"],
            item["center_hole"]["id"],
        )
    )

    arrays = []
    suppressed_holes = set()
    for candidate in candidates:
        member_ids = [satellite["hole"]["id"] for satellite in candidate["satellites"]]
        if any(member_id in suppressed_holes for member_id in member_ids):
            continue

        array_id = f"ring_array_{len(arrays) + 1:03d}"
        arrays.append(
            {
                "id": array_id,
                "type": "circular_hole_array",
                "center_hole_id": candidate["center_hole"]["id"],
                "center": candidate["center_hole"]["center"],
                "array_radius": round_float(candidate["array_radius"]),
                "satellite_radius": round_float(candidate["satellite_radius"]),
                "member_hole_ids": member_ids,
                "member_count": candidate["member_count"],
                "max_radial_deviation": round_float(candidate["radial_deviation"]),
                "max_angular_gap_degrees": round_float(candidate["max_angular_gap"]),
                "annotation_policy": "annotate_center_hole_only",
            }
        )
        suppressed_holes.update(member_ids)

    for hole in holes:
        if hole["id"] in suppressed_holes:
            hole["selected_for_annotation"] = False
            owner = next(
                (
                    array["id"]
                    for array in arrays
                    if hole["id"] in array["member_hole_ids"]
                ),
                None,
            )
            hole["suppressed_by"] = owner

    return arrays


def build_hole_topology_edges(holes):
    edges = []
    for left_index, left_hole in enumerate(holes):
        for right_hole in holes[left_index + 1 :]:
            dx = right_hole["center"][0] - left_hole["center"][0]
            dy = right_hole["center"][1] - left_hole["center"][1]
            edges.append(
                {
                    "source": left_hole["id"],
                    "target": right_hole["id"],
                    "distance": round_float(math.hypot(dx, dy)),
                    "dx": round_float(dx),
                    "dy": round_float(dy),
                    "same_primary_radius": abs(
                        float(left_hole["primary_radius"]) - float(right_hole["primary_radius"])
                    )
                    <= 1e-6,
                }
            )
    return edges


def build_reference_edges(part_bbox):
    return {
        "left": {
            "type": "vertical_edge",
            "x": part_bbox["min_x"],
            "from": [part_bbox["min_x"], part_bbox["min_y"]],
            "to": [part_bbox["min_x"], part_bbox["max_y"]],
        },
        "right": {
            "type": "vertical_edge",
            "x": part_bbox["max_x"],
            "from": [part_bbox["max_x"], part_bbox["min_y"]],
            "to": [part_bbox["max_x"], part_bbox["max_y"]],
        },
        "bottom": {
            "type": "horizontal_edge",
            "y": part_bbox["min_y"],
            "from": [part_bbox["min_x"], part_bbox["min_y"]],
            "to": [part_bbox["max_x"], part_bbox["min_y"]],
        },
        "top": {
            "type": "horizontal_edge",
            "y": part_bbox["max_y"],
            "from": [part_bbox["min_x"], part_bbox["max_y"]],
            "to": [part_bbox["max_x"], part_bbox["max_y"]],
        },
    }


def choose_references(hole, part_bbox, reference_mode):
    center_x, center_y = part_bbox["center"]
    hole_x, hole_y = hole["center"]
    above_horizontal = hole_y >= center_y
    right_of_vertical = hole_x >= center_x

    if reference_mode == "upper_right_for_upper_half" and above_horizontal:
        x_edge = "right"
        y_edge = "top"
    else:
        x_edge = "right" if right_of_vertical else "left"
        y_edge = "top" if above_horizontal else "bottom"

    x_value = part_bbox["max_x"] if x_edge == "right" else part_bbox["min_x"]
    y_value = part_bbox["max_y"] if y_edge == "top" else part_bbox["min_y"]
    x_distance = abs(x_value - hole_x)
    y_distance = abs(y_value - hole_y)

    return {
        "relative_position": {
            "horizontal_divider": "above" if above_horizontal else "below",
            "vertical_divider": "right" if right_of_vertical else "left",
        },
        "reference_edges": {
            "x": x_edge,
            "y": y_edge,
        },
        "dimensions": [
            {
                "axis": "x",
                "from": f"{x_edge}_edge",
                "to": "hole_center_x",
                "value": round_float(x_distance),
            },
            {
                "axis": "y",
                "from": f"{y_edge}_edge",
                "to": "hole_center_y",
                "value": round_float(y_distance),
            },
        ],
    }


def build_annotations(holes, part_bbox, reference_mode):
    annotations = []
    for hole in holes:
        if not hole["selected_for_annotation"]:
            continue
        reference_data = choose_references(hole, part_bbox, reference_mode)
        annotations.append(
            {
                "id": f"annotation_{len(annotations) + 1:03d}",
                "hole_id": hole["id"],
                "center": hole["center"],
                "radii": hole["radii"],
                "diameters": hole["diameters"],
                "source_entity_ids": hole["entity_ids"],
                **reference_data,
            }
        )
    return annotations


def add_entity_bbox(entity):
    entity_copy = deepcopy(entity)
    bbox = bbox_from_points(entity_points_for_bbox(entity))
    if bbox is not None:
        entity_copy["bbox"] = {key: round_float(value) for key, value in bbox.items()}
    return entity_copy


def filter_and_annotate(
    cad_data,
    center_tol,
    radius_tol,
    outer_tol,
    array_distance_tol,
    array_min_count,
    ring_max_angular_gap,
    reference_mode,
):
    entities = cad_data.get("entities", [])

    raw_part_bbox = None
    entity_bboxes = {}
    for entity in entities:
        bbox = bbox_from_points(entity_points_for_bbox(entity))
        entity_bboxes[entity.get("id")] = bbox
        raw_part_bbox = merge_bbox(raw_part_bbox, bbox)
    part_bbox = enrich_bbox(raw_part_bbox)

    hole_features = group_concentric_circles(entities, center_tol, radius_tol)
    hole_circle_ids = {
        entity_id
        for hole in hole_features
        for entity_id in hole["entity_ids"]
        if entity_id is not None
    }

    outer_boundary_entities = []
    other_entities = []
    for entity in entities:
        entity_id = entity.get("id")
        if entity_id in hole_circle_ids:
            continue
        entity_bbox = entity_bboxes.get(entity_id)
        enriched_entity = add_entity_bbox(entity)
        if entity_touches_part_bbox(entity_bbox, raw_part_bbox, outer_tol):
            outer_boundary_entities.append(enriched_entity)
        else:
            other_entities.append(enriched_entity)

    ring_arrays = detect_ring_arrays(
        hole_features,
        radius_tol=radius_tol,
        distance_tol=array_distance_tol,
        min_count=array_min_count,
        max_angular_gap=ring_max_angular_gap,
    )
    topology_edges = build_hole_topology_edges(hole_features)
    annotations = build_annotations(hole_features, part_bbox, reference_mode)
    reference_edges = build_reference_edges(part_bbox)

    return {
        "metadata": {
            "source_metadata": cad_data.get("metadata", {}),
            "source_summary": cad_data.get("summary", {}),
            "processor": os.path.basename(__file__),
            "parameters": {
                "center_tol": center_tol,
                "radius_tol": radius_tol,
                "outer_tol": outer_tol,
                "array_distance_tol": array_distance_tol,
                "array_min_count": array_min_count,
                "ring_max_angular_gap": ring_max_angular_gap,
                "reference_mode": reference_mode,
            },
        },
        "part": {
            "bbox": part_bbox,
            "division_lines": {
                "vertical": {
                    "x": part_bbox["center"][0],
                    "from": [part_bbox["center"][0], part_bbox["min_y"]],
                    "to": [part_bbox["center"][0], part_bbox["max_y"]],
                },
                "horizontal": {
                    "y": part_bbox["center"][1],
                    "from": [part_bbox["min_x"], part_bbox["center"][1]],
                    "to": [part_bbox["max_x"], part_bbox["center"][1]],
                },
            },
            "reference_edges": reference_edges,
        },
        "collections": {
            "outer_boundary_entities": outer_boundary_entities,
            "hole_features": hole_features,
            "other_entities": other_entities,
        },
        "hole_topology": {
            "edges": topology_edges,
            "ring_arrays": ring_arrays,
        },
        "annotations": annotations,
    }


def parse_args():
    parser = argparse.ArgumentParser(
        description=(
            "Filter CAD entity JSON into boundary/hole collections and create "
            "hole-center reference annotations."
        )
    )
    parser.add_argument("--input", default="../Output/JSON/26-1.json", help="Input entity JSON path.")
    parser.add_argument("--output", default="../Output/JSON/26-1_hole_annotations.json", help="Output annotation JSON path.")
    parser.add_argument("--center-tol", type=float, default=1e-3, help="Concentric center tolerance.")
    parser.add_argument("--radius-tol", type=float, default=1e-3, help="Radius grouping tolerance.")
    parser.add_argument("--outer-tol", type=float, default=1e-3, help="Boundary bbox touch tolerance.")
    parser.add_argument(
        "--array-distance-tol",
        type=float,
        default=1e-2,
        help="Circular array radius tolerance.",
    )
    parser.add_argument(
        "--array-min-count",
        type=int,
        default=3,
        help="Minimum satellite holes for circular array detection.",
    )
    parser.add_argument(
        "--ring-max-angular-gap",
        type=float,
        default=180.0,
        help="Maximum angular gap for a full circular array candidate.",
    )
    parser.add_argument(
        "--reference-mode",
        choices=("upper_right_for_upper_half", "quadrant"),
        default="upper_right_for_upper_half",
        help=(
            "upper_right_for_upper_half follows the requested upper-half rule; "
            "quadrant uses left/right and top/bottom by the center dividers."
        ),
    )
    return parser.parse_args()


def main():
    args = parse_args()
    with open(args.input, "r", encoding="utf-8") as input_file:
        cad_data = json.load(input_file)

    result = filter_and_annotate(
        cad_data,
        center_tol=args.center_tol,
        radius_tol=args.radius_tol,
        outer_tol=args.outer_tol,
        array_distance_tol=args.array_distance_tol,
        array_min_count=args.array_min_count,
        ring_max_angular_gap=args.ring_max_angular_gap,
        reference_mode=args.reference_mode,
    )

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as output_file:
        json.dump(result, output_file, ensure_ascii=False, indent=4)

    print(f"Input: {args.input}")
    print(f"Output: {args.output}")
    print(f"Hole features: {len(result['collections']['hole_features'])}")
    print(f"Ring arrays: {len(result['hole_topology']['ring_arrays'])}")
    print(f"Annotations: {len(result['annotations'])}")


if __name__ == "__main__":
    main()
