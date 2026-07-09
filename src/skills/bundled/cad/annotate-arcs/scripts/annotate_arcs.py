import argparse
import json
import math
import os
from collections import deque

from annotate_vertical_lines import (
    collect_entities,
    entity_has_color_field,
    entity_is_white,
    format_number,
    part_bbox_from_entities,
    round_float,
    rounded_point,
)


PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
DEFAULT_INPUT = os.path.join(PROJECT_ROOT, "Output", "JSON", "26-1.json")
DEFAULT_OUTPUT = os.path.join(PROJECT_ROOT, "Output", "JSON", "26-1_arc_annotations.json")
DEFAULT_MAX_RADIUS_RATIO = 0.0
DEFAULT_MAX_SWEEP = 360.0
DEFAULT_BASE_OFFSET = 8.0
DEFAULT_TEXT_GAP = 1.0
DEFAULT_MIN_TEXT_GAP = 16.0
DEFAULT_CLUSTER_ANGLE_STEP = 60.0
DEFAULT_LARGE_ARC_SWEEP_THRESHOLD = 360.0
DEFAULT_ADJACENCY_TOL = 1e-3
DEFAULT_TANGENT_ANGLE_TOL = 15.0
DEFAULT_ADJACENT_ARC_HOP_LIMIT = 3
DEFAULT_CORNER_LANE_GAP = 6.0
DEFAULT_DIAMETER_SWEEP_THRESHOLD = 180.0
DEFAULT_LARGE_RADIUS_JOG_RATIO = 0.75
DEFAULT_CENTER_OUTSIDE_MARGIN_RATIO = 0.02
DEFAULT_CONCENTRIC_CENTER_TOL = 1e-3
DEFAULT_CONCENTRIC_ANGLE_STEP = 18.0
DEFAULT_CENTERLINE_AVOID_TOL = 3.0
DEFAULT_CENTERLINE_ANGLE_STEP = 30.0


def normalize_angle(angle):
    return float(angle) % 360.0


def ccw_sweep_angle(start_angle, end_angle):
    sweep = normalize_angle(end_angle) - normalize_angle(start_angle)
    if sweep < 0.0:
        sweep += 360.0
    return sweep


def angle_delta(left_angle, right_angle):
    return abs((float(left_angle) - float(right_angle) + 180.0) % 360.0 - 180.0)


def angle_in_arc_sweep(angle, arc, tol=1e-9):
    if str(arc.get("type", "")).upper() == "CIRCLE":
        return True

    sweep = float(arc.get("sweep_angle", 0.0))
    if sweep >= 360.0 - float(tol):
        return True

    start = normalize_angle(arc.get("start_angle", 0.0))
    relative = normalize_angle(float(angle) - start)
    return -float(tol) <= relative <= sweep + float(tol)


def angle_at_arc_fraction(arc, fraction):
    return normalize_angle(
        float(arc.get("start_angle", 0.0))
        + float(arc.get("sweep_angle", 0.0)) * float(fraction)
    )


def angle_point(center, radius, angle):
    radians = math.radians(float(angle))
    return [
        round_float(float(center[0]) + float(radius) * math.cos(radians)),
        round_float(float(center[1]) + float(radius) * math.sin(radians)),
    ]


def point_distance(left, right):
    return math.hypot(float(left[0]) - float(right[0]), float(left[1]) - float(right[1]))


def unit_from_angle(angle):
    radians = math.radians(float(angle))
    return math.cos(radians), math.sin(radians)


def angle_from_points(start, end):
    return normalize_angle(
        math.degrees(
            math.atan2(float(end[1]) - float(start[1]), float(end[0]) - float(start[0]))
        )
    )


def angle_delta_undirected(left_angle, right_angle):
    delta = abs((float(left_angle) - float(right_angle) + 90.0) % 180.0 - 90.0)
    return delta


def nearest_centerline_delta(angle):
    return min(angle_delta(angle, cardinal) for cardinal in (0.0, 90.0, 180.0, 270.0))


def is_centerline_aligned(angle, tol):
    return nearest_centerline_delta(angle) <= float(tol)


def tangent_angle_for_arc_endpoint(arc, endpoint_name):
    if endpoint_name == "start":
        return normalize_angle(float(arc["start_angle"]) + 90.0)
    return normalize_angle(float(arc["end_angle"]) + 90.0)


def opposite_endpoint_name(endpoint_name):
    return "end" if endpoint_name == "start" else "start"


def readable_text_angle(angle):
    angle = normalize_angle(angle)
    if 90.0 < angle < 270.0:
        angle = normalize_angle(angle + 180.0)
    return angle


def bbox_diagonal(part_bbox):
    if not part_bbox:
        return None
    return math.hypot(float(part_bbox["width"]), float(part_bbox["height"]))


def format_radius_text(radius, precision):
    return f"R{format_number(round(float(radius), int(precision)), precision=int(precision))}"


def format_spherical_radius_text(radius, precision):
    return f"SR{format_number(round(float(radius), int(precision)), precision=int(precision))}"


def format_diameter_text(radius, precision):
    diameter = float(radius) * 2.0
    return f"\u03a6{format_number(round(diameter, int(precision)), precision=int(precision))}"


def format_arc_length_text(radius, sweep_angle, precision):
    arc_length = math.radians(float(sweep_angle)) * float(radius)
    return f"\u2322{format_number(round(arc_length, int(precision)), precision=int(precision))}"


def truthy_metadata_value(value):
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in {"1", "true", "yes", "y", "sphere", "spherical"}


def entity_is_spherical(entity):
    for key in ("is_spherical", "spherical", "sphere", "\u7403\u9762"):
        if truthy_metadata_value(entity.get(key)):
            return True

    for key in ("surface_type", "feature_type", "geometry_role"):
        value = entity.get(key)
        if value is not None and str(value).strip().lower() in {"sphere", "spherical", "ball"}:
            return True
    return False


def normalized_dimension_intent(value):
    if value is None:
        return "auto"
    text = str(value).strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "r": "radius",
        "rad": "radius",
        "radius": "radius",
        "sr": "radius",
        "d": "diameter",
        "dia": "diameter",
        "diameter": "diameter",
        "phi": "diameter",
        "arc": "arc_length",
        "arc_length": "arc_length",
        "length": "arc_length",
        "auto": "auto",
    }
    return aliases.get(text, "auto")


def arc_dimension_mode(arc, dimension_intent, diameter_sweep_threshold):
    intent = "auto"
    for value in (
        arc.get("dimension_intent"),
        arc.get("annotation_intent"),
        arc.get("measurement_intent"),
        dimension_intent,
    ):
        intent = normalized_dimension_intent(value)
        if intent != "auto":
            break
    if intent == "arc_length":
        return "ARC_LENGTH"
    if intent == "radius":
        return "ARC_RADIUS"
    if intent == "diameter":
        return "ARC_DIAMETER"
    if str(arc.get("type", "")).upper() == "CIRCLE":
        return "ARC_DIAMETER"
    if float(arc.get("sweep_angle", 0.0)) > float(diameter_sweep_threshold):
        return "ARC_DIAMETER"
    return "ARC_RADIUS"


def arc_dimension_value(arc, dimension_mode):
    radius = float(arc["radius"])
    if dimension_mode == "ARC_DIAMETER":
        return radius * 2.0
    if dimension_mode == "ARC_LENGTH":
        return math.radians(float(arc.get("sweep_angle", 0.0))) * radius
    return radius


def arc_dimension_symbol(arc, dimension_mode):
    if dimension_mode == "ARC_DIAMETER":
        return "\u03a6"
    if dimension_mode == "ARC_LENGTH":
        return "\u2322"
    return "SR" if arc.get("is_spherical") else "R"


def format_arc_dimension_text(arc, dimension_mode, precision):
    if dimension_mode == "ARC_DIAMETER":
        return format_diameter_text(arc["radius"], precision)
    if dimension_mode == "ARC_LENGTH":
        return format_arc_length_text(arc["radius"], arc.get("sweep_angle", 0.0), precision)
    if arc.get("is_spherical"):
        return format_spherical_radius_text(arc["radius"], precision)
    return format_radius_text(arc["radius"], precision)


def arc_to_feature(entity, min_radius, allow_missing_color):
    if entity.get("type", "").upper() != "ARC":
        return None
    if not entity_is_white(entity, allow_missing_color=allow_missing_color):
        return None

    center = entity.get("center")
    if not center or len(center) < 2 or entity.get("radius") is None:
        return None

    radius = float(entity["radius"])
    if radius <= min_radius:
        return None

    start_angle = normalize_angle(entity.get("start_angle", 0.0))
    end_angle = normalize_angle(entity.get("end_angle", 0.0))
    sweep = ccw_sweep_angle(start_angle, end_angle)
    mid_angle = normalize_angle(start_angle + sweep / 2.0)

    return {
        "id": entity.get("id"),
        "type": "ARC",
        "layer": entity.get("layer"),
        "center": rounded_point(center),
        "radius": round_float(radius),
        "start_angle": round_float(start_angle),
        "end_angle": round_float(end_angle),
        "sweep_angle": round_float(sweep),
        "mid_angle": round_float(mid_angle),
        "start_point": angle_point(center, radius, start_angle),
        "end_point": angle_point(center, radius, end_angle),
        "mid_point": angle_point(center, radius, mid_angle),
        "is_spherical": entity_is_spherical(entity),
        "dimension_intent": normalized_dimension_intent(
            entity.get("dimension_intent")
            or entity.get("annotation_intent")
            or entity.get("measurement_intent")
        ),
        "color": entity.get("color"),
        "aci_color": entity.get("aci_color"),
        "effective_aci_color": entity.get("effective_aci_color"),
        "effective_color_name": entity.get("effective_color_name"),
        "color_source": entity.get("color_source"),
    }


def circle_to_feature(entity, min_radius, allow_missing_color):
    if entity.get("type", "").upper() != "CIRCLE":
        return None
    if not entity_is_white(entity, allow_missing_color=allow_missing_color):
        return None

    center = entity.get("center")
    if not center or len(center) < 2 or entity.get("radius") is None:
        return None

    radius = float(entity["radius"])
    if radius <= min_radius:
        return None

    return {
        "id": entity.get("id"),
        "type": "CIRCLE",
        "layer": entity.get("layer"),
        "center": rounded_point(center),
        "radius": round_float(radius),
        "start_angle": 0.0,
        "end_angle": 360.0,
        "sweep_angle": 360.0,
        "mid_angle": 0.0,
        "start_point": angle_point(center, radius, 0.0),
        "end_point": angle_point(center, radius, 180.0),
        "mid_point": angle_point(center, radius, 0.0),
        "is_spherical": entity_is_spherical(entity),
        "dimension_intent": normalized_dimension_intent(
            entity.get("dimension_intent")
            or entity.get("annotation_intent")
            or entity.get("measurement_intent")
        ),
        "color": entity.get("color"),
        "aci_color": entity.get("aci_color"),
        "effective_aci_color": entity.get("effective_aci_color"),
        "effective_color_name": entity.get("effective_color_name"),
        "color_source": entity.get("color_source"),
    }


def curve_to_feature(entity, min_radius, allow_missing_color, include_circles):
    feature = arc_to_feature(entity, min_radius, allow_missing_color)
    if feature is not None:
        return feature
    if include_circles:
        return circle_to_feature(entity, min_radius, allow_missing_color)
    return None


def collect_arc_features(entities, min_radius, allow_missing_color, include_circles=False):
    return [
        feature
        for entity in entities
        for feature in [curve_to_feature(entity, min_radius, allow_missing_color, include_circles)]
        if feature is not None
    ]


def line_to_edge_feature(entity, allow_missing_color):
    if entity.get("type", "").upper() != "LINE":
        return None
    if not entity_is_white(entity, allow_missing_color=allow_missing_color):
        return None

    start = entity.get("start_point")
    end = entity.get("end_point")
    if not start or not end or len(start) < 2 or len(end) < 2:
        return None

    length = point_distance(start, end)
    if length <= 1e-9:
        return None

    return {
        "id": entity.get("id"),
        "type": "LINE",
        "layer": entity.get("layer"),
        "start_point": rounded_point(start),
        "end_point": rounded_point(end),
        "length": round_float(length),
        "angle": round_float(angle_from_points(start, end)),
        "source_ids": [entity.get("id")] if entity.get("id") is not None else [],
        "color": entity.get("color"),
        "aci_color": entity.get("aci_color"),
        "effective_aci_color": entity.get("effective_aci_color"),
        "effective_color_name": entity.get("effective_color_name"),
        "color_source": entity.get("color_source"),
    }


def collect_line_edge_features(entities, allow_missing_color):
    return [
        feature
        for entity in entities
        for feature in [line_to_edge_feature(entity, allow_missing_color)]
        if feature is not None
    ]


def compact_line_edge(edge):
    return {
        "id": edge.get("id"),
        "type": "LINE",
        "layer": edge.get("layer"),
        "start_point": edge.get("start_point"),
        "end_point": edge.get("end_point"),
        "length": edge.get("length"),
        "angle": edge.get("angle"),
    }


def edge_endpoint(edge, endpoint_name):
    return edge[f"{endpoint_name}_point"]


def endpoints_close(left, right, tol):
    return point_distance(left, right) <= float(tol)


def line_intersection(left_edge, right_edge, parallel_tol=1e-9):
    p = left_edge["start_point"]
    p2 = left_edge["end_point"]
    q = right_edge["start_point"]
    q2 = right_edge["end_point"]

    r = [float(p2[0]) - float(p[0]), float(p2[1]) - float(p[1])]
    s = [float(q2[0]) - float(q[0]), float(q2[1]) - float(q[1])]
    denominator = r[0] * s[1] - r[1] * s[0]
    if abs(denominator) <= float(parallel_tol):
        return None

    qp = [float(q[0]) - float(p[0]), float(q[1]) - float(p[1])]
    t = (qp[0] * s[1] - qp[1] * s[0]) / denominator
    return [
        round_float(float(p[0]) + t * r[0]),
        round_float(float(p[1]) + t * r[1]),
    ]


def line_candidates_at_point(point, tangent_angle, line_features, adjacency_tol, tangent_angle_tol):
    candidates = []
    for line in line_features:
        touching_endpoint = None
        touching_distance = None
        for endpoint_name in ("start", "end"):
            distance = point_distance(point, edge_endpoint(line, endpoint_name))
            if distance <= float(adjacency_tol) and (
                touching_distance is None or distance < touching_distance
            ):
                touching_endpoint = endpoint_name
                touching_distance = distance

        if touching_endpoint is None:
            continue

        tangent_delta = angle_delta_undirected(tangent_angle, line["angle"])
        if tangent_delta > float(tangent_angle_tol):
            continue

        candidates.append(
            {
                "line": line,
                "touching_endpoint": touching_endpoint,
                "touching_distance": round_float(touching_distance),
                "tangent_delta": round_float(tangent_delta),
            }
        )

    return sorted(
        candidates,
        key=lambda candidate: (
            float(candidate["tangent_delta"]),
            float(candidate["touching_distance"]),
            -float(candidate["line"]["length"]),
            str(candidate["line"].get("id") or ""),
        ),
    )


def traversable_arc_candidates_at_point(
    point,
    tangent_angle,
    current_arc,
    arc_features,
    visited_arc_endpoints,
    adjacency_tol,
    tangent_angle_tol,
):
    candidates = []
    for arc in arc_features:
        if arc.get("id") == current_arc.get("id"):
            continue

        for endpoint_name in ("start", "end"):
            endpoint_key = (arc.get("id"), endpoint_name)
            if endpoint_key in visited_arc_endpoints:
                continue

            endpoint = edge_endpoint(arc, endpoint_name)
            distance = point_distance(point, endpoint)
            if distance > float(adjacency_tol):
                continue

            endpoint_tangent = tangent_angle_for_arc_endpoint(arc, endpoint_name)
            tangent_delta = angle_delta_undirected(tangent_angle, endpoint_tangent)
            if tangent_delta > float(tangent_angle_tol):
                continue

            candidates.append(
                {
                    "arc": arc,
                    "touching_endpoint": endpoint_name,
                    "touching_distance": round_float(distance),
                    "tangent_delta": round_float(tangent_delta),
                }
            )

    return sorted(
        candidates,
        key=lambda candidate: (
            float(candidate["tangent_delta"]),
            float(candidate["touching_distance"]),
            float(candidate["arc"]["radius"]),
            str(candidate["arc"].get("id") or ""),
        ),
    )


def find_adjacent_line_edge(
    arc,
    endpoint_name,
    line_features,
    arc_features,
    adjacency_tol,
    tangent_angle_tol,
    adjacent_arc_hop_limit,
):
    start_point = edge_endpoint(arc, endpoint_name)
    start_tangent = tangent_angle_for_arc_endpoint(arc, endpoint_name)
    queue = deque(
        [
            {
                "point": start_point,
                "tangent_angle": start_tangent,
                "hop_count": 0,
                "via_arc_ids": [],
                "trace": [],
                "visited_arc_endpoints": {(arc.get("id"), endpoint_name)},
            }
        ]
    )

    while queue:
        state = queue.popleft()
        line_candidates = line_candidates_at_point(
            state["point"],
            state["tangent_angle"],
            line_features=line_features,
            adjacency_tol=adjacency_tol,
            tangent_angle_tol=tangent_angle_tol,
        )
        if line_candidates:
            winner = line_candidates[0]
            return {
                "edge": winner["line"],
                "touching_endpoint": winner["touching_endpoint"],
                "touching_distance": winner["touching_distance"],
                "tangent_delta": winner["tangent_delta"],
                "hop_count": state["hop_count"],
                "via_arc_ids": state["via_arc_ids"],
                "trace": state["trace"],
            }

        if state["hop_count"] >= int(adjacent_arc_hop_limit):
            continue

        for candidate in traversable_arc_candidates_at_point(
            state["point"],
            state["tangent_angle"],
            current_arc=arc,
            arc_features=arc_features,
            visited_arc_endpoints=state["visited_arc_endpoints"],
            adjacency_tol=adjacency_tol,
            tangent_angle_tol=tangent_angle_tol,
        ):
            neighbor = candidate["arc"]
            touched_endpoint = candidate["touching_endpoint"]
            exit_endpoint = opposite_endpoint_name(touched_endpoint)
            next_visited = set(state["visited_arc_endpoints"])
            next_visited.add((neighbor.get("id"), touched_endpoint))
            next_visited.add((neighbor.get("id"), exit_endpoint))
            queue.append(
                {
                    "point": edge_endpoint(neighbor, exit_endpoint),
                    "tangent_angle": tangent_angle_for_arc_endpoint(neighbor, exit_endpoint),
                    "hop_count": state["hop_count"] + 1,
                    "via_arc_ids": state["via_arc_ids"] + [neighbor.get("id")],
                    "trace": state["trace"]
                    + [
                        {
                            "arc_id": neighbor.get("id"),
                            "enter_endpoint": touched_endpoint,
                            "exit_endpoint": exit_endpoint,
                            "tangent_delta": candidate["tangent_delta"],
                        }
                    ],
                    "visited_arc_endpoints": next_visited,
                }
            )

    return None


def side_from_point(point, part_bbox):
    if not part_bbox:
        return "right" if float(point[0]) >= 0.0 else "left"
    center_x = float(part_bbox["center"][0])
    return "right" if float(point[0]) >= center_x else "left"


def rejected_candidate(arc, reason):
    return {
        "arc_id": arc.get("id"),
        "radius": arc.get("radius"),
        "sweep_angle": arc.get("sweep_angle"),
        "reason": reason,
    }


def select_arc_features(
    arc_features,
    part_bbox,
    strategy,
    max_radius,
    max_radius_ratio,
    max_sweep,
    radius_group_tol,
    radius_precision,
    deduplicate_radius,
):
    if strategy == "all":
        return arc_features, []

    rejected = []
    selected_candidates = []
    diagonal = bbox_diagonal(part_bbox)
    effective_max_radius = max_radius
    if effective_max_radius is None and diagonal is not None and max_radius_ratio > 0:
        effective_max_radius = diagonal * float(max_radius_ratio)

    for arc in arc_features:
        if effective_max_radius is not None and float(arc["radius"]) > float(effective_max_radius):
            rejected.append(rejected_candidate(arc, "radius_larger_than_strategy_maximum"))
            continue
        if max_sweep > 0 and float(arc["sweep_angle"]) > float(max_sweep):
            rejected.append(rejected_candidate(arc, "sweep_larger_than_strategy_maximum"))
            continue
        selected_candidates.append(arc)

    if not deduplicate_radius:
        return selected_candidates, rejected

    groups = {}
    for arc in selected_candidates:
        if radius_precision >= 0:
            key = format_radius_text(arc["radius"], radius_precision)
        elif radius_group_tol > 0:
            key = round(float(arc["radius"]) / float(radius_group_tol))
        else:
            key = round(float(arc["radius"]), 6)
        groups.setdefault(key, []).append(arc)

    selected = []
    part_center = part_bbox["center"] if part_bbox else [0.0, 0.0]
    for group in groups.values():
        winner = max(
            group,
            key=lambda arc: (
                point_distance(arc["mid_point"], part_center),
                float(arc["radius"]),
                float(arc["sweep_angle"]),
                str(arc.get("id") or ""),
            ),
        )
        selected.append(winner)
        for arc in group:
            if arc is not winner:
                rejected.append(rejected_candidate(arc, "duplicate_radius_represented_elsewhere"))

    return sorted(selected, key=lambda arc: (float(arc["radius"]), str(arc.get("id") or ""))), rejected


def compact_arc(arc):
    return {
        "id": arc["id"],
        "type": arc["type"],
        "layer": arc.get("layer"),
        "center": arc["center"],
        "radius": arc["radius"],
        "start_angle": arc["start_angle"],
        "end_angle": arc["end_angle"],
        "sweep_angle": arc["sweep_angle"],
        "mid_angle": arc["mid_angle"],
        "start_point": arc["start_point"],
        "end_point": arc["end_point"],
        "mid_point": arc["mid_point"],
        "is_spherical": arc.get("is_spherical", False),
        "dimension_intent": arc.get("dimension_intent", "auto"),
    }


def leader_angle_for_arc(arc, part_bbox):
    return arc["mid_angle"]


def candidate_dimension_angles(arc, preferred_angle, centerline_avoid_tol, centerline_angle_step):
    preferred_angle = normalize_angle(preferred_angle)
    candidates = [preferred_angle]
    for offset in (
        centerline_angle_step,
        -centerline_angle_step,
        45.0,
        -45.0,
        15.0,
        -15.0,
        60.0,
        -60.0,
    ):
        candidates.append(normalize_angle(preferred_angle + float(offset)))

    for fraction in (0.5, 0.35, 0.65, 0.25, 0.75, 0.15, 0.85):
        candidates.append(angle_at_arc_fraction(arc, fraction))

    unique = []
    seen = set()
    for angle in candidates:
        key = round(normalize_angle(angle), 6)
        if key in seen:
            continue
        seen.add(key)
        if angle_in_arc_sweep(angle, arc):
            unique.append(normalize_angle(angle))

    if not unique:
        unique.append(preferred_angle)

    def score(angle):
        centerline_penalty = 1000.0 if is_centerline_aligned(angle, centerline_avoid_tol) else 0.0
        return (
            centerline_penalty,
            angle_delta(angle, preferred_angle),
            nearest_centerline_delta(angle),
        )

    return sorted(unique, key=score)


def choose_dimension_angle_for_arc(
    arc,
    centerline_avoid_tol,
    centerline_angle_step,
    preferred_angle=None,
):
    if preferred_angle is None:
        preferred_angle = arc.get("mid_angle", 0.0)
    return candidate_dimension_angles(
        arc,
        preferred_angle=preferred_angle,
        centerline_avoid_tol=centerline_avoid_tol,
        centerline_angle_step=centerline_angle_step,
    )[0]


def offset_dimension_angle_for_target(
    target,
    angle_offset,
    centerline_avoid_tol,
    centerline_angle_step,
):
    arc = target.get("arc", {})
    base_angle = float(target.get("leader_angle", target.get("radius_angle", 0.0)))
    desired = normalize_angle(base_angle + float(angle_offset))
    if isinstance(arc, dict) and angle_in_arc_sweep(desired, arc):
        if not is_centerline_aligned(desired, centerline_avoid_tol):
            return desired

    if isinstance(arc, dict):
        return choose_dimension_angle_for_arc(
            arc,
            centerline_avoid_tol=centerline_avoid_tol,
            centerline_angle_step=centerline_angle_step,
            preferred_angle=desired,
        )
    return desired


def point_outside_bbox(point, bbox, margin=0.0):
    if not bbox:
        return False
    return (
        float(point[0]) < float(bbox["min_x"]) - float(margin)
        or float(point[0]) > float(bbox["max_x"]) + float(margin)
        or float(point[1]) < float(bbox["min_y"]) - float(margin)
        or float(point[1]) > float(bbox["max_y"]) + float(margin)
    )


def jogged_radius_reason(arc, part_bbox, large_radius_jog_ratio, center_outside_margin_ratio):
    if not part_bbox:
        return None

    diagonal = bbox_diagonal(part_bbox)
    margin = float(diagonal or 0.0) * float(center_outside_margin_ratio)
    if point_outside_bbox(arc["center"], part_bbox, margin=margin):
        return "center_outside_view"

    if diagonal and large_radius_jog_ratio > 0:
        if float(arc["radius"]) > float(diagonal) * float(large_radius_jog_ratio):
            return "radius_large_relative_to_view"
    return None


def normal_sign_away_from_part(radius_point, leader_angle, part_bbox):
    if not part_bbox:
        return 1.0

    unit_x, unit_y = unit_from_angle(leader_angle)
    normal = [-unit_y, unit_x]
    out_vector = [
        float(radius_point[0]) - float(part_bbox["center"][0]),
        float(radius_point[1]) - float(part_bbox["center"][1]),
    ]
    return 1.0 if normal[0] * out_vector[0] + normal[1] * out_vector[1] >= 0.0 else -1.0


def jogged_leader_layout(
    radius_point,
    leader_angle,
    base_offset,
    text_gap,
    part_bbox=None,
    normal_sign=None,
):
    unit_x, unit_y = unit_from_angle(leader_angle)
    normal_x, normal_y = -unit_y, unit_x
    if normal_sign is None:
        normal_sign = normal_sign_away_from_part(radius_point, leader_angle, part_bbox)

    first_length = max(float(base_offset) * 0.65, 4.0)
    jog_length = max(float(base_offset) * 0.85, 6.0)
    second_length = max(float(base_offset) * 0.85, 6.0)

    first = [
        float(radius_point[0]) + unit_x * first_length,
        float(radius_point[1]) + unit_y * first_length,
    ]
    second = [
        first[0] + normal_x * float(normal_sign) * jog_length,
        first[1] + normal_y * float(normal_sign) * jog_length,
    ]
    end = [
        second[0] + unit_x * second_length,
        second[1] + unit_y * second_length,
    ]
    text_insert = [
        end[0] + unit_x * float(text_gap),
        end[1] + unit_y * float(text_gap),
    ]

    return {
        "leader_end_point": rounded_point(end),
        "text_insert": rounded_point(text_insert),
        "leader_polyline_points": [
            rounded_point(radius_point),
            rounded_point(first),
            rounded_point(second),
            rounded_point(end),
        ],
        "jog_normal_sign": float(normal_sign),
        "jog_first_length": round_float(first_length),
        "jog_offset": round_float(jog_length),
        "jog_second_length": round_float(second_length),
    }


def horizontal_text_insert_point(leader_end, leader_angle, text, text_gap):
    unit_x, unit_y = unit_from_angle(leader_angle)
    text_width = max(len(str(text)) * 2.6, 5.0)
    x_gap = max(float(text_gap), 1.0)
    y_gap = max(float(text_gap) * 0.35, 0.35)
    if unit_x >= 0.0:
        x = float(leader_end[0]) + x_gap
    else:
        x = float(leader_end[0]) - text_width - x_gap
    return [
        round_float(x),
        round_float(float(leader_end[1]) + y_gap if unit_y >= 0.0 else float(leader_end[1]) - y_gap),
    ]


def radial_dimension_line_layout(center, radius_point, visible_start):
    center_point = rounded_point(center)
    arc_contact_point = rounded_point(radius_point)
    visible_start_point = rounded_point(visible_start)
    return {
        "dimension_line_start_point": visible_start_point,
        "dimension_line_end_point": arc_contact_point,
        "dimension_line_points": [
            visible_start_point,
            arc_contact_point,
        ],
        "center_constraint_line_points": [
            center_point,
            arc_contact_point,
        ],
        "dimension_line_center_point": center_point,
        "dimension_line_arc_contact_point": arc_contact_point,
        "dimension_line_alignment": "leader_collinear_with_center",
        "dimension_line_constraint": "visible_line_points_to_center",
        "dimension_arrow_policy": "single_arrow_at_arc_contact",
        "arrowhead_tip_point": arc_contact_point,
        "arrowhead_tail_point": visible_start_point,
        "arrowhead_contact_point": arc_contact_point,
        "arrowhead_contact_geometry": "arc_contour",
    }


def text_leader_polyline_points(layout):
    leader_points = layout.get("leader_polyline_points")
    if isinstance(leader_points, list) and len(leader_points) >= 3:
        return [rounded_point(point) for point in leader_points[1:]]
    return []


def unit_vector(vector):
    length = math.hypot(float(vector[0]), float(vector[1]))
    if length <= 1e-9:
        return None
    return [float(vector[0]) / length, float(vector[1]) / length]


def arc_length_extension_direction(arc):
    start = arc["start_point"]
    end = arc["end_point"]
    chord = [float(end[0]) - float(start[0]), float(end[1]) - float(start[1])]
    normal = unit_vector([-chord[1], chord[0]])
    if normal is None:
        normal = unit_from_angle(float(arc.get("mid_angle", 0.0)))
        return [normal[0], normal[1]]

    chord_mid = [(float(start[0]) + float(end[0])) / 2.0, (float(start[1]) + float(end[1])) / 2.0]
    bulge = [
        float(arc["mid_point"][0]) - chord_mid[0],
        float(arc["mid_point"][1]) - chord_mid[1],
    ]
    if normal[0] * bulge[0] + normal[1] * bulge[1] < 0.0:
        normal = [-normal[0], -normal[1]]
    return normal


def line_circle_forward_intersection(point, direction, center, radius):
    dx, dy = direction
    px = float(point[0]) - float(center[0])
    py = float(point[1]) - float(center[1])
    b = px * dx + py * dy
    c = px * px + py * py - float(radius) * float(radius)
    disc = b * b - c
    if disc < 0.0:
        return None

    root = math.sqrt(max(disc, 0.0))
    roots = [-b - root, -b + root]
    positive_roots = [value for value in roots if value >= -1e-9]
    if positive_roots:
        t = min(positive_roots)
    else:
        t = max(roots, key=abs)
    return [
        round_float(float(point[0]) + dx * t),
        round_float(float(point[1]) + dy * t),
    ]


def build_arc_length_layout(arc, base_offset, text_gap):
    center = arc["center"]
    radius = float(arc["radius"])
    dimension_radius = radius + float(base_offset)
    direction = arc_length_extension_direction(arc)
    start_outer = line_circle_forward_intersection(
        arc["start_point"],
        direction,
        center,
        dimension_radius,
    )
    end_outer = line_circle_forward_intersection(
        arc["end_point"],
        direction,
        center,
        dimension_radius,
    )

    if start_outer is None:
        start_outer = angle_point(center, dimension_radius, arc["start_angle"])
    if end_outer is None:
        end_outer = angle_point(center, dimension_radius, arc["end_angle"])

    text_angle = float(arc.get("mid_angle", 0.0))
    text_insert = angle_point(center, dimension_radius + float(text_gap), text_angle)
    return {
        "render_style": "arc_length",
        "dimension_arc_center": rounded_point(center),
        "dimension_arc_radius": round_float(dimension_radius),
        "dimension_arc_start_angle": round_float(angle_from_points(center, start_outer)),
        "dimension_arc_end_angle": round_float(angle_from_points(center, end_outer)),
        "extension_direction": rounded_point(direction),
        "extension_start_inner": arc["start_point"],
        "extension_start_outer": start_outer,
        "extension_end_inner": arc["end_point"],
        "extension_end_outer": end_outer,
        "radius_point": arc["mid_point"],
        "leader_end_point": text_insert,
        "text_insert": text_insert,
    }


def text_insert_point(radius_point, leader_angle, base_offset, text_gap):
    unit_x, unit_y = unit_from_angle(leader_angle)
    distance = float(base_offset) + float(text_gap)
    return [
        round_float(float(radius_point[0]) + unit_x * distance),
        round_float(float(radius_point[1]) + unit_y * distance),
    ]


def leader_end_point(radius_point, leader_angle, base_offset):
    unit_x, unit_y = unit_from_angle(leader_angle)
    return [
        round_float(float(radius_point[0]) + unit_x * float(base_offset)),
        round_float(float(radius_point[1]) + unit_y * float(base_offset)),
    ]


def build_annotation_target(
    target_index,
    arc,
    part_bbox,
    base_offset,
    text_gap,
    radius_precision,
    dimension_mode,
    large_radius_jog_ratio,
    center_outside_margin_ratio,
    centerline_avoid_tol,
    centerline_angle_step,
):
    radius = float(arc["radius"])
    leader_angle = choose_dimension_angle_for_arc(
        arc,
        centerline_avoid_tol=centerline_avoid_tol,
        centerline_angle_step=centerline_angle_step,
        preferred_angle=leader_angle_for_arc(arc, part_bbox),
    )
    text_leader_angle = leader_angle
    radius_point = angle_point(arc["center"], radius, leader_angle)
    jog_reason = (
        jogged_radius_reason(
            arc,
            part_bbox=part_bbox,
            large_radius_jog_ratio=large_radius_jog_ratio,
            center_outside_margin_ratio=center_outside_margin_ratio,
        )
        if dimension_mode in {"ARC_RADIUS", "ARC_DIAMETER"}
        else None
    )
    text = format_arc_dimension_text(arc, dimension_mode, radius_precision)

    if dimension_mode == "ARC_LENGTH":
        layout = build_arc_length_layout(arc, base_offset=base_offset, text_gap=text_gap)
        radius_point = layout["radius_point"]
        leader_end = layout["leader_end_point"]
        text_insert = layout["text_insert"]
        render_style = layout["render_style"]
    elif jog_reason:
        layout = jogged_leader_layout(
            radius_point,
            text_leader_angle,
            base_offset=base_offset,
            text_gap=text_gap,
            part_bbox=part_bbox,
        )
        leader_end = layout["leader_end_point"]
        text_insert = horizontal_text_insert_point(
            leader_end,
            text_leader_angle,
            text,
            text_gap,
        )
        render_style = "jogged_leader"
    else:
        leader_end = leader_end_point(radius_point, text_leader_angle, base_offset)
        text_insert = horizontal_text_insert_point(
            leader_end,
            text_leader_angle,
            text,
            text_gap,
        )
        layout = {}
        render_style = "short_leader"

    side = side_from_point(leader_end, part_bbox)
    dimension_value = arc_dimension_value(arc, dimension_mode)
    dimension_symbol = arc_dimension_symbol(arc, dimension_mode)
    dimension_role = dimension_mode

    target = {
        "id": f"{dimension_mode}_{target_index:03d}",
        "type": "ARC",
        "dimension_mode": dimension_mode,
        "feature_role": dimension_role,
        "render_style": render_style,
        "arc_id": arc["id"],
        "arc": compact_arc(arc),
        "center": arc["center"],
        "radius": round_float(radius),
        "dimension_value": round_float(dimension_value),
        "dimension_symbol": dimension_symbol,
        "dimension_geometry": "diameter"
        if dimension_mode == "ARC_DIAMETER"
        else "arc_length"
        if dimension_mode == "ARC_LENGTH"
        else "radius",
        "radius_precision": int(radius_precision),
        "dimension_precision": int(radius_precision),
        "start_angle": arc["start_angle"],
        "end_angle": arc["end_angle"],
        "sweep_angle": arc["sweep_angle"],
        "radius_angle": round_float(leader_angle),
        "leader_angle": round_float(leader_angle),
        "text_leader_angle": round_float(text_leader_angle),
        "text_rotation": 0.0,
        "radius_point": radius_point,
        "leader_end_point": leader_end,
        "text_insert": text_insert,
        "dimension_side": side,
        "source_ids": [arc["id"]] if arc.get("id") is not None else [],
        "annotation_instruction": text,
        "selected_for_annotation": True,
    }
    if arc.get("is_spherical"):
        target["is_spherical"] = True
    if dimension_mode == "ARC_LENGTH":
        target.update(layout)
    else:
        if jog_reason:
            target["large_radius_jog_reason"] = jog_reason
            target.update(layout)
        if not target.get("leader_polyline_points"):
            target["leader_polyline_points"] = [
                rounded_point(radius_point),
                rounded_point(leader_end),
            ]
        target.update(
            radial_dimension_line_layout(
                arc["center"],
                radius_point,
                target["leader_polyline_points"][1],
            )
        )
        target["text_leader_polyline_points"] = text_leader_polyline_points(target)
    return target


def rejected_corner_candidate(arc, reason, details=None):
    result = rejected_candidate(arc, reason)
    result["dimension_mode"] = "ARC_CORNER_TO_TOP"
    if details:
        result.update(details)
    return result


def corner_dimension_side(corner_point, part_bbox):
    if not part_bbox:
        return side_from_point(corner_point, part_bbox)
    return "right" if float(corner_point[0]) >= float(part_bbox["center"][0]) else "left"


def corner_dimension_measure_x(corner_point, part_bbox, side, base_offset, lane_gap, lane_index):
    lane_offset = float(base_offset) + int(lane_index) * float(lane_gap)
    if not part_bbox:
        if side == "left":
            return float(corner_point[0]) - lane_offset
        return float(corner_point[0]) + lane_offset

    if side == "left":
        return min(float(part_bbox["min_x"]), float(corner_point[0])) - lane_offset
    return max(float(part_bbox["max_x"]), float(corner_point[0])) + lane_offset


def build_corner_to_top_annotation_target(
    target_index,
    arc,
    part_bbox,
    line_features,
    arc_features,
    base_offset,
    corner_lane_gap,
    lane_index,
    adjacency_tol,
    tangent_angle_tol,
    adjacent_arc_hop_limit,
):
    if not part_bbox:
        return None, rejected_corner_candidate(arc, "missing_part_bbox")

    start_adjacent = find_adjacent_line_edge(
        arc,
        "start",
        line_features=line_features,
        arc_features=arc_features,
        adjacency_tol=adjacency_tol,
        tangent_angle_tol=tangent_angle_tol,
        adjacent_arc_hop_limit=adjacent_arc_hop_limit,
    )
    end_adjacent = find_adjacent_line_edge(
        arc,
        "end",
        line_features=line_features,
        arc_features=arc_features,
        adjacency_tol=adjacency_tol,
        tangent_angle_tol=tangent_angle_tol,
        adjacent_arc_hop_limit=adjacent_arc_hop_limit,
    )
    if start_adjacent is None or end_adjacent is None:
        missing = []
        if start_adjacent is None:
            missing.append("start")
        if end_adjacent is None:
            missing.append("end")
        return None, rejected_corner_candidate(
            arc,
            "adjacent_line_edge_not_found",
            {"missing_arc_endpoints": missing},
        )

    start_edge = start_adjacent["edge"]
    end_edge = end_adjacent["edge"]
    if start_edge.get("id") == end_edge.get("id"):
        return None, rejected_corner_candidate(
            arc,
            "adjacent_line_edges_not_distinct",
            {"adjacent_edge_id": start_edge.get("id")},
        )

    corner_point = line_intersection(start_edge, end_edge)
    if corner_point is None:
        return None, rejected_corner_candidate(
            arc,
            "adjacent_line_edges_parallel",
            {
                "start_adjacent_edge_id": start_edge.get("id"),
                "end_adjacent_edge_id": end_edge.get("id"),
            },
        )

    top_y = float(part_bbox["max_y"])
    value = abs(top_y - float(corner_point[1]))
    if value <= 1e-9:
        return None, rejected_corner_candidate(
            arc,
            "corner_to_top_baseline_distance_is_zero",
            {"virtual_corner_point": corner_point, "top_baseline_y": round_float(top_y)},
        )

    side = corner_dimension_side(corner_point, part_bbox)
    measure_x = corner_dimension_measure_x(
        corner_point,
        part_bbox=part_bbox,
        side=side,
        base_offset=base_offset,
        lane_gap=corner_lane_gap,
        lane_index=lane_index,
    )
    measurement_start = rounded_point(corner_point)
    measurement_end = rounded_point([corner_point[0], top_y])
    dimension_line_start = [round_float(measure_x), round_float(corner_point[1])]
    dimension_line_end = [round_float(measure_x), round_float(top_y)]
    via_arc_ids = start_adjacent["via_arc_ids"] + end_adjacent["via_arc_ids"]
    source_ids = [
        source_id
        for source_id in [arc.get("id"), start_edge.get("id"), end_edge.get("id"), *via_arc_ids]
        if source_id is not None
    ]

    return {
        "id": f"ARC_CORNER_TO_TOP_{target_index:03d}",
        "type": "ARC",
        "dimension_mode": "ARC_CORNER_TO_TOP",
        "feature_role": "ARC_CORNER_TO_TOP",
        "render_style": "linear_to_top_baseline",
        "arc_id": arc["id"],
        "arc": compact_arc(arc),
        "center": arc["center"],
        "radius": arc["radius"],
        "start_angle": arc["start_angle"],
        "end_angle": arc["end_angle"],
        "sweep_angle": arc["sweep_angle"],
        "start_adjacent_edge_id": start_edge.get("id"),
        "end_adjacent_edge_id": end_edge.get("id"),
        "start_adjacent_edge": compact_line_edge(start_edge),
        "end_adjacent_edge": compact_line_edge(end_edge),
        "start_adjacent_trace": start_adjacent["trace"],
        "end_adjacent_trace": end_adjacent["trace"],
        "virtual_corner_point": measurement_start,
        "top_baseline_y": round_float(top_y),
        "top_reference_point": measurement_end,
        "y_distance": round_float(value),
        "dimension_value": round_float(value),
        "dimension_angle": 90.0,
        "linear_dimension_angle": 90.0,
        "dimension_side": side,
        "annotation_position": side,
        "dimension_base_point": rounded_point(
            [
                measure_x,
                (float(corner_point[1]) + top_y) / 2.0,
            ]
        ),
        "measurement_start_point": measurement_start,
        "measurement_end_point": measurement_end,
        "dimension_line_start_point": dimension_line_start,
        "dimension_line_end_point": dimension_line_end,
        "projection_relation": "OUTSIDE_LEFT" if side == "left" else "OUTSIDE_RIGHT",
        "dimension_projection": round_float(measure_x),
        "outside_dimension_projection": round_float(measure_x),
        "source_ids": source_ids,
        "annotation_instruction": format_number(value),
        "selected_for_annotation": True,
    }, None


def text_position(target):
    return target["text_insert"]


def text_positions_are_close(left, right, min_text_gap):
    return point_distance(text_position(left), text_position(right)) < float(min_text_gap)


def cluster_close_targets(annotation_targets, min_text_gap):
    clusters = []
    visited = set()
    for start_index, target in enumerate(annotation_targets):
        if start_index in visited:
            continue
        cluster = []
        pending = [start_index]
        visited.add(start_index)
        while pending:
            current_index = pending.pop()
            current = annotation_targets[current_index]
            cluster.append(current)
            for other_index, other in enumerate(annotation_targets):
                if other_index in visited:
                    continue
                if text_positions_are_close(current, other, min_text_gap):
                    visited.add(other_index)
                    pending.append(other_index)
        clusters.append(cluster)
    return clusters


def recompute_target_layout(target, leader_angle, base_offset, text_gap):
    center = target.get("center")
    radius = target.get("radius")
    text = target.get("annotation_instruction", "")
    text_leader_angle = leader_angle
    if center is not None and radius is not None:
        radius_point = angle_point(center, radius, leader_angle)
        target["radius_point"] = radius_point
        target["radius_angle"] = round_float(leader_angle)
    else:
        radius_point = target["radius_point"]

    if target.get("render_style") == "jogged_leader":
        layout = jogged_leader_layout(
            radius_point,
            text_leader_angle,
            base_offset=base_offset,
            text_gap=text_gap,
            normal_sign=target.get("jog_normal_sign"),
        )
        leader_end = layout["leader_end_point"]
        text_insert = horizontal_text_insert_point(
            leader_end,
            text_leader_angle,
            text,
            text_gap,
        )
        target.update(layout)
    else:
        leader_end = leader_end_point(radius_point, text_leader_angle, base_offset)
        text_insert = horizontal_text_insert_point(
            leader_end,
            text_leader_angle,
            text,
            text_gap,
        )
        target["leader_polyline_points"] = [
            rounded_point(radius_point),
            rounded_point(leader_end),
        ]

    target["leader_angle"] = round_float(leader_angle)
    target["text_leader_angle"] = round_float(text_leader_angle)
    target["text_rotation"] = 0.0
    target["leader_end_point"] = leader_end
    target["text_insert"] = text_insert
    if target.get("dimension_mode") in {"ARC_RADIUS", "ARC_DIAMETER"} and center is not None:
        target.update(
            radial_dimension_line_layout(
                center,
                radius_point,
                target["leader_polyline_points"][1],
            )
        )
        target["text_leader_polyline_points"] = text_leader_polyline_points(
            target,
        )


def spread_cluster(
    cluster,
    base_offset,
    text_gap,
    cluster_angle_step,
    centerline_avoid_tol,
    centerline_angle_step,
):
    if len(cluster) <= 1:
        return

    sorted_cluster = sorted(
        cluster,
        key=lambda target: (
            float(target["text_insert"][1]),
            float(target["text_insert"][0]),
            float(target["radius"]),
            str(target.get("arc_id") or ""),
        ),
    )
    middle = (len(sorted_cluster) - 1) / 2.0
    for index, target in enumerate(sorted_cluster):
        angle_offset = (index - middle) * float(cluster_angle_step)
        leader_angle = offset_dimension_angle_for_target(
            target,
            angle_offset=angle_offset,
            centerline_avoid_tol=centerline_avoid_tol,
            centerline_angle_step=centerline_angle_step,
        )
        recompute_target_layout(
            target,
            leader_angle,
            base_offset=base_offset,
            text_gap=text_gap,
        )


def center_group_key(target, center_tol):
    center = target.get("center")
    if not center or len(center) < 2:
        return None
    tol = max(float(center_tol), 1e-9)
    return (round(float(center[0]) / tol), round(float(center[1]) / tol))


def spread_concentric_annotation_targets(
    annotation_targets,
    base_offset,
    text_gap,
    center_tol,
    concentric_angle_step,
    centerline_avoid_tol,
    centerline_angle_step,
):
    if center_tol <= 0 or concentric_angle_step <= 0:
        return annotation_targets

    groups = {}
    for target in annotation_targets:
        if target.get("dimension_mode") not in {"ARC_RADIUS", "ARC_DIAMETER"}:
            continue
        key = center_group_key(target, center_tol)
        if key is None:
            continue
        groups.setdefault(key, []).append(target)

    for group in groups.values():
        if len(group) <= 1:
            continue
        sorted_group = sorted(
            group,
            key=lambda target: (
                float(target.get("radius", 0.0)),
                float(target.get("sweep_angle", 0.0)),
                str(target.get("arc_id") or ""),
            ),
        )
        middle = (len(sorted_group) - 1) / 2.0
        for index, target in enumerate(sorted_group):
            leader_angle = offset_dimension_angle_for_target(
                target,
                angle_offset=(index - middle) * float(concentric_angle_step),
                centerline_avoid_tol=centerline_avoid_tol,
                centerline_angle_step=centerline_angle_step,
            )
            recompute_target_layout(
                target,
                leader_angle,
                base_offset=base_offset,
                text_gap=text_gap,
            )
    return annotation_targets


def spread_close_annotation_targets(
    annotation_targets,
    base_offset,
    text_gap,
    min_text_gap,
    cluster_angle_step,
    centerline_avoid_tol,
    centerline_angle_step,
):
    if min_text_gap <= 0 or cluster_angle_step <= 0:
        return annotation_targets

    for cluster in cluster_close_targets(annotation_targets, min_text_gap):
        spread_cluster(
            cluster,
            base_offset=base_offset,
            text_gap=text_gap,
            cluster_angle_step=cluster_angle_step,
            centerline_avoid_tol=centerline_avoid_tol,
            centerline_angle_step=centerline_angle_step,
        )
    return annotation_targets


def build_arc_annotations(
    cad_data,
    min_radius,
    max_radius,
    max_radius_ratio,
    max_sweep,
    strategy,
    radius_group_tol,
    radius_precision,
    deduplicate_radius,
    base_offset,
    text_gap,
    min_text_gap,
    cluster_angle_step,
    allow_missing_color,
    include_rejected,
    large_arc_sweep_threshold=DEFAULT_LARGE_ARC_SWEEP_THRESHOLD,
    adjacency_tol=DEFAULT_ADJACENCY_TOL,
    tangent_angle_tol=DEFAULT_TANGENT_ANGLE_TOL,
    adjacent_arc_hop_limit=DEFAULT_ADJACENT_ARC_HOP_LIMIT,
    corner_lane_gap=DEFAULT_CORNER_LANE_GAP,
    diameter_sweep_threshold=DEFAULT_DIAMETER_SWEEP_THRESHOLD,
    large_radius_jog_ratio=DEFAULT_LARGE_RADIUS_JOG_RATIO,
    center_outside_margin_ratio=DEFAULT_CENTER_OUTSIDE_MARGIN_RATIO,
    concentric_center_tol=DEFAULT_CONCENTRIC_CENTER_TOL,
    concentric_angle_step=DEFAULT_CONCENTRIC_ANGLE_STEP,
    centerline_avoid_tol=DEFAULT_CENTERLINE_AVOID_TOL,
    centerline_angle_step=DEFAULT_CENTERLINE_ANGLE_STEP,
    dimension_intent="auto",
    include_circles=False,
):
    entities = collect_entities(cad_data)
    part_bbox = part_bbox_from_entities(entities)
    input_has_color_fields = any(entity_has_color_field(entity) for entity in entities)
    effective_allow_missing_color = allow_missing_color or not input_has_color_fields

    arc_entities = [
        entity
        for entity in entities
        if entity.get("type", "").upper() == "ARC"
    ]
    circle_entities = [
        entity
        for entity in entities
        if entity.get("type", "").upper() == "CIRCLE"
    ]
    arc_features = collect_arc_features(
        entities,
        min_radius=min_radius,
        allow_missing_color=effective_allow_missing_color,
        include_circles=include_circles,
    )
    topology_arc_features = collect_arc_features(
        entities,
        min_radius=0.0,
        allow_missing_color=effective_allow_missing_color,
        include_circles=False,
    )
    line_features = collect_line_edge_features(
        entities,
        allow_missing_color=effective_allow_missing_color,
    )
    selected_arc_features, rejected = select_arc_features(
        arc_features,
        part_bbox=part_bbox,
        strategy=strategy,
        max_radius=max_radius,
        max_radius_ratio=max_radius_ratio,
        max_sweep=max_sweep,
        radius_group_tol=radius_group_tol,
        radius_precision=radius_precision,
        deduplicate_radius=deduplicate_radius,
    )

    annotation_targets = []
    side_counts = {"left": 0, "right": 0}
    for index, arc in enumerate(selected_arc_features, start=1):
        dimension_mode = arc_dimension_mode(
            arc,
            dimension_intent=dimension_intent,
            diameter_sweep_threshold=diameter_sweep_threshold,
        )
        if (
            0.0 < float(large_arc_sweep_threshold) < float(arc["sweep_angle"])
            <= float(diameter_sweep_threshold)
            and dimension_mode == "ARC_RADIUS"
        ):
            side = side_from_point(arc["mid_point"], part_bbox)
            lane_index = side_counts[side]
            target, corner_rejection = build_corner_to_top_annotation_target(
                index,
                arc,
                part_bbox=part_bbox,
                line_features=line_features,
                arc_features=topology_arc_features,
                base_offset=base_offset,
                corner_lane_gap=corner_lane_gap,
                lane_index=lane_index,
                adjacency_tol=adjacency_tol,
                tangent_angle_tol=tangent_angle_tol,
                adjacent_arc_hop_limit=adjacent_arc_hop_limit,
            )
            if target is None:
                rejected.append(corner_rejection)
                continue

            annotation_targets.append(target)
            side_counts[target["dimension_side"]] = side_counts.get(target["dimension_side"], 0) + 1
            continue

        annotation_targets.append(
            build_annotation_target(
                index,
                arc,
                part_bbox=part_bbox,
                base_offset=base_offset,
                text_gap=text_gap,
                radius_precision=radius_precision,
                dimension_mode=dimension_mode,
                large_radius_jog_ratio=large_radius_jog_ratio,
                center_outside_margin_ratio=center_outside_margin_ratio,
                centerline_avoid_tol=centerline_avoid_tol,
                centerline_angle_step=centerline_angle_step,
            )
        )

    radial_annotation_targets = [
        target
        for target in annotation_targets
        if target.get("dimension_mode") in {"ARC_RADIUS", "ARC_DIAMETER"}
    ]
    spread_concentric_annotation_targets(
        radial_annotation_targets,
        base_offset=base_offset,
        text_gap=text_gap,
        center_tol=concentric_center_tol,
        concentric_angle_step=concentric_angle_step,
        centerline_avoid_tol=centerline_avoid_tol,
        centerline_angle_step=centerline_angle_step,
    )
    spread_close_annotation_targets(
        radial_annotation_targets,
        base_offset=base_offset,
        text_gap=text_gap,
        min_text_gap=min_text_gap,
        cluster_angle_step=cluster_angle_step,
        centerline_avoid_tol=centerline_avoid_tol,
        centerline_angle_step=centerline_angle_step,
    )

    return {
        "metadata": {
            "source_metadata": cad_data.get("metadata", {}),
            "source_summary": cad_data.get("summary", {}),
            "processor": os.path.basename(__file__),
            "parameters": {
                "min_radius": min_radius,
                "max_radius": max_radius,
                "max_radius_ratio": max_radius_ratio,
                "max_sweep": max_sweep,
                "strategy": strategy,
                "radius_group_tol": radius_group_tol,
                "radius_precision": radius_precision,
                "deduplicate_radius": deduplicate_radius,
                "base_offset": base_offset,
                "text_gap": text_gap,
                "min_text_gap": min_text_gap,
                "cluster_angle_step": cluster_angle_step,
                "allow_missing_color": allow_missing_color,
                "input_has_color_fields": input_has_color_fields,
                "missing_color_fallback_used": effective_allow_missing_color and not allow_missing_color,
                "include_rejected": include_rejected,
                "large_arc_sweep_threshold": large_arc_sweep_threshold,
                "adjacency_tol": adjacency_tol,
                "tangent_angle_tol": tangent_angle_tol,
                "adjacent_arc_hop_limit": adjacent_arc_hop_limit,
                "corner_lane_gap": corner_lane_gap,
                "diameter_sweep_threshold": diameter_sweep_threshold,
                "large_radius_jog_ratio": large_radius_jog_ratio,
                "center_outside_margin_ratio": center_outside_margin_ratio,
                "concentric_center_tol": concentric_center_tol,
                "concentric_angle_step": concentric_angle_step,
                "centerline_avoid_tol": centerline_avoid_tol,
                "centerline_angle_step": centerline_angle_step,
                "dimension_intent": dimension_intent,
                "include_circles": include_circles,
                "top_baseline_strategy": "part_bbox_max_y",
            },
        },
        "summary": {
            "total_entity_count": len(entities),
            "arc_entity_count": len(arc_entities),
            "circle_entity_count": len(circle_entities),
            "white_arc_count": sum(1 for curve in arc_features if curve.get("type") == "ARC"),
            "white_circle_count": sum(1 for curve in arc_features if curve.get("type") == "CIRCLE"),
            "white_curve_count": len(arc_features),
            "white_line_edge_count": len(line_features),
            "selected_arc_count": len(selected_arc_features),
            "annotation_target_count": len(annotation_targets),
            "arc_radius_annotation_target_count": sum(
                1
                for target in annotation_targets
                if target.get("dimension_mode") == "ARC_RADIUS"
            ),
            "arc_diameter_annotation_target_count": sum(
                1
                for target in annotation_targets
                if target.get("dimension_mode") == "ARC_DIAMETER"
            ),
            "arc_length_annotation_target_count": sum(
                1
                for target in annotation_targets
                if target.get("dimension_mode") == "ARC_LENGTH"
            ),
            "arc_corner_to_top_annotation_target_count": sum(
                1
                for target in annotation_targets
                if target.get("dimension_mode") == "ARC_CORNER_TO_TOP"
            ),
            "diameter_candidate_count": sum(
                1
                for arc in selected_arc_features
                if arc_dimension_mode(
                    arc,
                    dimension_intent=dimension_intent,
                    diameter_sweep_threshold=diameter_sweep_threshold,
                )
                == "ARC_DIAMETER"
            ),
            "jogged_leader_target_count": sum(
                1
                for target in annotation_targets
                if target.get("render_style") == "jogged_leader"
            ),
            "rejected_candidate_count": len(rejected),
        },
        "part": {
            "bbox": part_bbox,
        },
        "collections": {
            "white_arcs": arc_features,
            "selected_arcs": selected_arc_features,
        },
        "annotation_targets": annotation_targets,
        "rejected_candidates": rejected if include_rejected else [],
    }


def parse_args():
    parser = argparse.ArgumentParser(
        description="Create radius annotation targets from white ARC entities in parsed CAD JSON."
    )
    parser.add_argument("--input", default=DEFAULT_INPUT, help="Input parsed CAD JSON path.")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="Output arc annotation JSON path.")
    parser.add_argument(
        "--strategy",
        choices=("fillet", "all"),
        default="fillet",
        help="fillet selects representative contour fillets; all annotates every qualifying white ARC.",
    )
    parser.add_argument("--min-radius", type=float, default=0.75, help="Only annotate arcs with radius greater than this value.")
    parser.add_argument("--max-radius", type=float, default=None, help="Optional absolute maximum radius to annotate.")
    parser.add_argument(
        "--max-radius-ratio",
        type=float,
        default=DEFAULT_MAX_RADIUS_RATIO,
        help="When --max-radius is omitted, suppress arcs above this fraction of the part bbox diagonal; <=0 disables.",
    )
    parser.add_argument(
        "--max-sweep",
        type=float,
        default=DEFAULT_MAX_SWEEP,
        help="Suppress arcs with sweep angle larger than this value in fillet strategy; <=0 disables.",
    )
    parser.add_argument(
        "--radius-group-tol",
        type=float,
        default=0.25,
        help="Radius grouping tolerance when radius precision is negative.",
    )
    parser.add_argument(
        "--radius-precision",
        type=int,
        default=0,
        help="Decimal places for R text and default duplicate grouping.",
    )
    parser.add_argument(
        "--allow-duplicate-radius",
        action="store_true",
        help="Allow multiple selected arcs with the same displayed radius.",
    )
    parser.add_argument("--base-offset", type=float, default=DEFAULT_BASE_OFFSET, help="Short leader length beyond the arc point.")
    parser.add_argument("--text-gap", type=float, default=DEFAULT_TEXT_GAP, help="Gap between leader endpoint and radius text.")
    parser.add_argument(
        "--min-text-gap",
        type=float,
        default=DEFAULT_MIN_TEXT_GAP,
        help="Fan out arc leaders when generated text inserts are closer than this distance.",
    )
    parser.add_argument(
        "--cluster-angle-step",
        type=float,
        default=DEFAULT_CLUSTER_ANGLE_STEP,
        help="Angle step used to fan out dense arc radius annotations.",
    )
    parser.add_argument(
        "--allow-missing-color",
        action="store_true",
        help="Treat arcs without any color fields as white for legacy JSON inputs.",
    )
    parser.add_argument(
        "--include-rejected",
        action="store_true",
        help="Write suppressed arc candidates and reasons to the output JSON.",
    )
    parser.add_argument(
        "--large-arc-sweep-threshold",
        type=float,
        default=DEFAULT_LARGE_ARC_SWEEP_THRESHOLD,
        help="Legacy corner-to-top annotation for radius arcs above this sweep; defaults to disabled.",
    )
    parser.add_argument(
        "--adjacency-tol",
        type=float,
        default=DEFAULT_ADJACENCY_TOL,
        help="Endpoint tolerance for finding adjacent line/arc edges.",
    )
    parser.add_argument(
        "--tangent-angle-tol",
        type=float,
        default=DEFAULT_TANGENT_ANGLE_TOL,
        help="Maximum undirected angle difference when matching tangent-continuous edges.",
    )
    parser.add_argument(
        "--adjacent-arc-hop-limit",
        type=int,
        default=DEFAULT_ADJACENT_ARC_HOP_LIMIT,
        help="Maximum number of tangent ARC hops allowed before reaching an adjacent LINE.",
    )
    parser.add_argument(
        "--corner-lane-gap",
        type=float,
        default=DEFAULT_CORNER_LANE_GAP,
        help="Gap between outside lanes for large-arc corner-to-top dimensions.",
    )
    parser.add_argument(
        "--diameter-sweep-threshold",
        type=float,
        default=DEFAULT_DIAMETER_SWEEP_THRESHOLD,
        help="Arcs above this sweep angle use diameter text instead of radius text.",
    )
    parser.add_argument(
        "--large-radius-jog-ratio",
        type=float,
        default=DEFAULT_LARGE_RADIUS_JOG_RATIO,
        help="Use a jogged leader when radius is above this fraction of the part bbox diagonal; <=0 disables this test.",
    )
    parser.add_argument(
        "--center-outside-margin-ratio",
        type=float,
        default=DEFAULT_CENTER_OUTSIDE_MARGIN_RATIO,
        help="BBox diagonal margin used when deciding whether the true center is outside the view.",
    )
    parser.add_argument(
        "--concentric-center-tol",
        type=float,
        default=DEFAULT_CONCENTRIC_CENTER_TOL,
        help="Center tolerance used to group concentric arcs for lane spreading.",
    )
    parser.add_argument(
        "--concentric-angle-step",
        type=float,
        default=DEFAULT_CONCENTRIC_ANGLE_STEP,
        help="Angle step used to separate concentric arc leaders.",
    )
    parser.add_argument(
        "--centerline-avoid-tol",
        type=float,
        default=DEFAULT_CENTERLINE_AVOID_TOL,
        help="Avoid leader angles within this many degrees of 0/90/180/270 centerline directions.",
    )
    parser.add_argument(
        "--centerline-angle-step",
        type=float,
        default=DEFAULT_CENTERLINE_ANGLE_STEP,
        help="Preferred angle nudge when an arc leader would coincide with a centerline direction.",
    )
    parser.add_argument(
        "--dimension-intent",
        choices=("auto", "radius", "diameter", "arc_length"),
        default="auto",
        help="Force radius, diameter, or arc-length annotation intent; auto follows sweep angle.",
    )
    parser.add_argument(
        "--include-circles",
        action="store_true",
        help="Also create diameter targets for CIRCLE entities; leave off when hole annotations already cover circles.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    with open(args.input, "r", encoding="utf-8") as file:
        cad_data = json.load(file)

    annotation_data = build_arc_annotations(
        cad_data,
        min_radius=args.min_radius,
        max_radius=args.max_radius,
        max_radius_ratio=args.max_radius_ratio,
        max_sweep=args.max_sweep,
        strategy=args.strategy,
        radius_group_tol=args.radius_group_tol,
        radius_precision=args.radius_precision,
        deduplicate_radius=not args.allow_duplicate_radius,
        base_offset=args.base_offset,
        text_gap=args.text_gap,
        min_text_gap=args.min_text_gap,
        cluster_angle_step=args.cluster_angle_step,
        allow_missing_color=args.allow_missing_color,
        include_rejected=args.include_rejected,
        large_arc_sweep_threshold=args.large_arc_sweep_threshold,
        adjacency_tol=args.adjacency_tol,
        tangent_angle_tol=args.tangent_angle_tol,
        adjacent_arc_hop_limit=args.adjacent_arc_hop_limit,
        corner_lane_gap=args.corner_lane_gap,
        diameter_sweep_threshold=args.diameter_sweep_threshold,
        large_radius_jog_ratio=args.large_radius_jog_ratio,
        center_outside_margin_ratio=args.center_outside_margin_ratio,
        concentric_center_tol=args.concentric_center_tol,
        concentric_angle_step=args.concentric_angle_step,
        centerline_avoid_tol=args.centerline_avoid_tol,
        centerline_angle_step=args.centerline_angle_step,
        dimension_intent=args.dimension_intent,
        include_circles=args.include_circles,
    )

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as file:
        json.dump(annotation_data, file, ensure_ascii=False, indent=4)

    summary = annotation_data["summary"]
    print(f"Input JSON: {args.input}")
    print(f"Output JSON: {args.output}")
    print(
        "White curves: "
        f"{summary['white_curve_count']} "
        f"(arcs {summary['white_arc_count']} / {summary['arc_entity_count']}) -> "
        f"selected: {summary['selected_arc_count']} -> "
        f"annotation targets: {summary['annotation_target_count']} "
        f"(R {summary['arc_radius_annotation_target_count']}, "
        f"Phi {summary['arc_diameter_annotation_target_count']}, "
        f"ArcLen {summary['arc_length_annotation_target_count']}, "
        f"jogged {summary['jogged_leader_target_count']})"
    )


if __name__ == "__main__":
    main()
