import argparse
import json
import os

from annotate_vertical_lines import (
    collect_entities,
    entity_has_color_field,
    entity_is_white,
    format_number,
    interval_gap,
    line_length,
    min_endpoint_distance,
    part_bbox_from_entities,
    round_float,
    rounded_point,
)


PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
DEFAULT_INPUT = os.path.join(PROJECT_ROOT, "Output", "JSON", "左支架体其一.json")
DEFAULT_OUTPUT = os.path.join(
    PROJECT_ROOT,
    "Output",
    "JSON",
    "左支架体其一_horizontal_line_annotations.json",
)


def line_to_horizontal_feature(entity, horizontal_tol, min_line_length, allow_missing_color):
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
    if abs(y1 - y2) > horizontal_tol:
        return None

    length = line_length(start, end)
    if length <= min_line_length:
        return None

    x_min = min(x1, x2)
    x_max = max(x1, x2)
    y = (y1 + y2) / 2.0
    return {
        "id": entity.get("id"),
        "type": "LINE",
        "layer": entity.get("layer"),
        "y": round_float(y),
        "x_min": round_float(x_min),
        "x_max": round_float(x_max),
        "length": round_float(length),
        "start_point": rounded_point(start),
        "end_point": rounded_point(end),
        "bbox": {
            "min_x": round_float(x_min),
            "max_x": round_float(x_max),
            "min_y": round_float(min(y1, y2)),
            "max_y": round_float(max(y1, y2)),
        },
        "color": entity.get("color"),
        "aci_color": entity.get("aci_color"),
        "effective_aci_color": entity.get("effective_aci_color"),
        "effective_color_name": entity.get("effective_color_name"),
        "color_source": entity.get("color_source"),
    }


def horizontal_lines_are_related(left, right, topology_gap):
    x_gap = interval_gap(
        float(left["x_min"]),
        float(left["x_max"]),
        float(right["x_min"]),
        float(right["x_max"]),
    )
    endpoint_gap = min_endpoint_distance(left, right)
    return x_gap <= topology_gap or endpoint_gap <= topology_gap, x_gap, endpoint_gap


def horizontal_line_pair_relation(left, right, same_edge_gap, topology_gap, horizontal_tol):
    y_gap = abs(float(left["y"]) - float(right["y"]))
    if y_gap <= horizontal_tol or y_gap >= same_edge_gap:
        return None

    is_related, x_gap, endpoint_gap = horizontal_lines_are_related(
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
        float(line["y"]),
        float(line["x_min"]),
        float(line["x_max"]),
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
            float(line["x_max"]) - float(line["x_min"]),
            str(line.get("id") or ""),
        ),
    )


def group_lines_by_y(lines, horizontal_tol):
    rows = []
    current = None
    for line in sorted(lines, key=line_sort_key):
        y = float(line["y"])
        if current is None or abs(y - current["base_y"]) > horizontal_tol:
            current = {
                "index": len(rows),
                "base_y": y,
                "y_values": [y],
                "lines": [line],
            }
            rows.append(current)
            continue
        current["y_values"].append(y)
        current["lines"].append(line)

    for row in rows:
        row["y"] = sum(row["y_values"]) / len(row["y_values"])
        row["lines"].sort(key=line_sort_key)
    return rows


def split_lines_by_x(lines, topology_gap):
    groups = []
    current = []
    current_min_x = None
    current_max_x = None

    for line in sorted(
        lines,
        key=lambda item: (
            float(item["x_min"]),
            float(item["x_max"]),
            float(item["y"]),
        ),
    ):
        x_min = float(line["x_min"])
        x_max = float(line["x_max"])
        if not current:
            current = [line]
            current_min_x = x_min
            current_max_x = x_max
            continue

        if interval_gap(current_min_x, current_max_x, x_min, x_max) <= topology_gap:
            current.append(line)
            current_min_x = min(current_min_x, x_min)
            current_max_x = max(current_max_x, x_max)
            continue

        groups.append(current)
        current = [line]
        current_min_x = x_min
        current_max_x = x_max

    if current:
        groups.append(current)
    return groups


def collect_related_row_lines(bottom_row, top_row, same_edge_gap, topology_gap, horizontal_tol):
    bottom_related = {}
    top_related = {}
    best_x_gap = None
    best_endpoint_gap = None

    for bottom in bottom_row["lines"]:
        for top in top_row["lines"]:
            relation = horizontal_line_pair_relation(
                bottom,
                top,
                same_edge_gap=same_edge_gap,
                topology_gap=topology_gap,
                horizontal_tol=horizontal_tol,
            )
            if relation is None:
                continue
            bottom_related[id(bottom)] = bottom
            top_related[id(top)] = top
            x_gap = relation["x_gap"]
            endpoint_gap = relation["endpoint_gap"]
            best_x_gap = x_gap if best_x_gap is None else min(best_x_gap, x_gap)
            best_endpoint_gap = (
                endpoint_gap
                if best_endpoint_gap is None
                else min(best_endpoint_gap, endpoint_gap)
            )

    if not bottom_related or not top_related:
        return None
    return {
        "bottom_lines": list(bottom_related.values()),
        "top_lines": list(top_related.values()),
        "x_gap": best_x_gap,
        "endpoint_gap": best_endpoint_gap,
    }


def expand_row_lines_by_x(seed_lines, row_lines, topology_gap):
    seed_ids = {id(line) for line in seed_lines}
    expanded = []
    for group in split_lines_by_x(row_lines, topology_gap=topology_gap):
        if any(id(line) in seed_ids for line in group):
            expanded.extend(group)
    return expanded


def choose_center_side_row(bottom_row, top_row, part_center_y):
    bottom_distance = abs(float(bottom_row["y"]) - part_center_y)
    top_distance = abs(float(top_row["y"]) - part_center_y)
    if bottom_distance < top_distance:
        return bottom_row, top_row
    if top_distance < bottom_distance:
        return top_row, bottom_row

    bottom_length = sum(float(line["length"]) for line in bottom_row["lines"])
    top_length = sum(float(line["length"]) for line in top_row["lines"])
    if bottom_length >= top_length:
        return bottom_row, top_row
    return top_row, bottom_row


def build_row_pair_candidates(rows, part_center_y, same_edge_gap, topology_gap, horizontal_tol):
    candidates = []
    if same_edge_gap <= horizontal_tol:
        return candidates

    for bottom_index, bottom_row in enumerate(rows):
        for top_row in rows[bottom_index + 1 :]:
            y_gap = abs(float(top_row["y"]) - float(bottom_row["y"]))
            if y_gap >= same_edge_gap:
                break
            if y_gap <= horizontal_tol:
                continue

            related = collect_related_row_lines(
                bottom_row,
                top_row,
                same_edge_gap=same_edge_gap,
                topology_gap=topology_gap,
                horizontal_tol=horizontal_tol,
            )
            if related is None:
                continue

            selected_row, paired_row = choose_center_side_row(
                bottom_row,
                top_row,
                part_center_y=part_center_y,
            )
            selected_lines = (
                related["bottom_lines"]
                if selected_row is bottom_row
                else related["top_lines"]
            )
            paired_lines = (
                related["top_lines"]
                if selected_row is bottom_row
                else related["bottom_lines"]
            )
            selected_lines = expand_row_lines_by_x(
                selected_lines,
                selected_row["lines"],
                topology_gap=topology_gap,
            )
            paired_lines = expand_row_lines_by_x(
                paired_lines,
                paired_row["lines"],
                topology_gap=topology_gap,
            )
            candidates.append(
                {
                    "bottom_row": bottom_row,
                    "top_row": top_row,
                    "selected_row": selected_row,
                    "paired_row": paired_row,
                    "selected_lines": selected_lines,
                    "paired_lines": paired_lines,
                    "thickness": y_gap,
                    "x_gap": related["x_gap"],
                    "endpoint_gap": related["endpoint_gap"],
                }
            )

    candidates.sort(
        key=lambda candidate: (
            abs(float(candidate["selected_row"]["y"]) - part_center_y),
            float(candidate["thickness"]),
            min(float(candidate["bottom_row"]["y"]), float(candidate["top_row"]["y"])),
        )
    )
    return candidates


def build_edge_component(selected_lines, paired_lines, part_center_y, selection_rule):
    component_lines = selected_lines + paired_lines
    selected = representative_line(selected_lines) or representative_line(component_lines)
    ys = [float(line["y"]) for line in component_lines]
    edge_lines = selected_lines or component_lines
    x_mins = [float(line["x_min"]) for line in edge_lines]
    x_maxs = [float(line["x_max"]) for line in edge_lines]
    component_x_mins = [float(line["x_min"]) for line in component_lines]
    component_x_maxs = [float(line["x_max"]) for line in component_lines]
    selected_y = float(selected["y"]) if selected else min(ys)
    paired_y_values = [float(line["y"]) for line in paired_lines]
    paired_y = None
    if paired_y_values:
        paired_y = sum(paired_y_values) / len(paired_y_values)

    selected_source_ids = source_ids_from_lines(selected_lines)
    paired_source_ids = source_ids_from_lines(paired_lines)
    selected_side = None
    if paired_y is not None:
        selected_side = "top" if selected_y >= paired_y else "bottom"
    elif selected_y >= part_center_y:
        selected_side = "top"
    else:
        selected_side = "bottom"

    return {
        "type": "horizontal_edge_component",
        "y": round_float(selected_y),
        "y_min": round_float(min(ys)),
        "y_max": round_float(max(ys)),
        "x_min": round_float(min(x_mins)),
        "x_max": round_float(max(x_maxs)),
        "component_x_min": round_float(min(component_x_mins)),
        "component_x_max": round_float(max(component_x_maxs)),
        "thickness": round_float(max(ys) - min(ys)),
        "line_count": len(component_lines),
        "outer_source_id": selected.get("id") if selected else None,
        "selected_source_id": selected.get("id") if selected else None,
        "selected_source_ids": selected_source_ids,
        "paired_source_ids": paired_source_ids,
        "source_ids": source_ids_from_lines(component_lines),
        "outer_selection": selected_side,
        "selection_rule": selection_rule,
        "center_distance": round_float(abs(selected_y - part_center_y)),
        "paired_y": round_float(paired_y) if paired_y is not None else None,
    }


def thickness_relation_from_edge(edge):
    return {
        "edge_id": edge["id"],
        "selected_source_ids": edge.get("selected_source_ids", []),
        "paired_source_ids": edge.get("paired_source_ids", []),
        "selected_y": edge["y"],
        "paired_y": edge.get("paired_y"),
        "thickness": edge["thickness"],
        "x_min": edge["x_min"],
        "x_max": edge["x_max"],
        "selection_rule": edge.get("selection_rule"),
        "relation": "thickness_pair_selected_by_center",
    }


def build_edge_components(lines, part_bbox, same_edge_gap, topology_gap, horizontal_tol):
    part_center_y = part_bbox["center"][1] if part_bbox else 0.0
    rows = group_lines_by_y(lines, horizontal_tol=horizontal_tol)
    candidates = build_row_pair_candidates(
        rows,
        part_center_y=part_center_y,
        same_edge_gap=same_edge_gap,
        topology_gap=topology_gap,
        horizontal_tol=horizontal_tol,
    )

    edge_components = []
    consumed_rows = set()
    consumed_line_ids = set()

    for candidate in candidates:
        bottom_index = candidate["bottom_row"]["index"]
        top_index = candidate["top_row"]["index"]
        if bottom_index in consumed_rows or top_index in consumed_rows:
            continue

        consumed_rows.add(bottom_index)
        consumed_rows.add(top_index)

        selected_ids = {id(line) for line in candidate["selected_lines"]}
        paired_ids = {id(line) for line in candidate["paired_lines"]}
        related_lines = list(
            {
                id(line): line
                for line in candidate["selected_lines"] + candidate["paired_lines"]
            }.values()
        )

        for group in split_lines_by_x(related_lines, topology_gap=topology_gap):
            selected_group = [line for line in group if id(line) in selected_ids]
            paired_group = [line for line in group if id(line) in paired_ids]
            if not selected_group or not paired_group:
                continue
            edge_components.append(
                build_edge_component(
                    selected_group,
                    paired_group,
                    part_center_y=part_center_y,
                    selection_rule="thickness_pair_closer_to_center",
                )
            )
            consumed_line_ids.update(id(line) for line in group)

    for row in rows:
        remaining_lines = [line for line in row["lines"] if id(line) not in consumed_line_ids]
        for group in split_lines_by_x(remaining_lines, topology_gap=topology_gap):
            edge_components.append(
                build_edge_component(
                    group,
                    [],
                    part_center_y=part_center_y,
                    selection_rule="single_horizontal_line",
                )
            )

    edge_components.sort(key=lambda edge: (edge["y"], edge["x_min"], edge["x_max"]))
    for index, edge in enumerate(edge_components, start=1):
        edge["id"] = f"HE{index:03d}"

    thickness_relations = [
        thickness_relation_from_edge(edge)
        for edge in edge_components
        if edge.get("selection_rule") == "thickness_pair_closer_to_center"
    ]
    return edge_components, thickness_relations


def compact_edge(edge):
    result = {
        "id": edge["id"],
        "y": edge["y"],
        "from": [edge["x_min"], edge["y"]],
        "to": [edge["x_max"], edge["y"]],
        "source_ids": edge["source_ids"],
        "outer_source_id": edge["outer_source_id"],
        "selected_source_id": edge.get("selected_source_id", edge["outer_source_id"]),
        "thickness": edge["thickness"],
        "selection_rule": edge.get("selection_rule"),
    }
    if edge.get("annotation_y_role"):
        result["annotation_y_role"] = edge["annotation_y_role"]
    return result


def edge_point_at_projection(edge, projection_x):
    x_min = float(edge["x_min"])
    x_max = float(edge["x_max"])
    x = min(max(float(projection_x), x_min), x_max)
    return [round_float(x), round_float(edge["y"])]


def edge_center_x(edge):
    return (float(edge["x_min"]) + float(edge["x_max"])) / 2.0


def annotation_position_from_matched_edge(matched_edge, part_bbox, side_counts, tol=1e-6):
    matched_edge_center_x = edge_center_x(matched_edge)
    part_center_x = part_bbox["center"][0] if part_bbox else 0.0
    if matched_edge_center_x < float(part_center_x) - tol:
        return "left", matched_edge_center_x, float(part_center_x), "matched_edge_left_of_center"
    if matched_edge_center_x > float(part_center_x) + tol:
        return "right", matched_edge_center_x, float(part_center_x), "matched_edge_right_of_center"
    if side_counts["left"] <= side_counts["right"]:
        return "left", matched_edge_center_x, float(part_center_x), "center_tie_balance_left"
    return "right", matched_edge_center_x, float(part_center_x), "center_tie_balance_right"


def build_annotation_target(
    target_index,
    top_edge,
    bottom_edge,
    part_bbox,
    lane_index,
    base_offset,
    lane_gap,
    strategy,
    annotation_position,
    matched_edge_center_x,
    part_center_x,
    position_decision,
):
    value = float(top_edge["y"]) - float(bottom_edge["y"])
    if value < 0:
        top_edge, bottom_edge = bottom_edge, top_edge
        value = -value

    if annotation_position == "left":
        if part_bbox:
            measure_x = float(part_bbox["min_x"]) - float(base_offset) - lane_index * float(lane_gap)
        else:
            measure_x = min(float(top_edge["x_min"]), float(bottom_edge["x_min"])) - float(base_offset)
        projection_relation = "OUTSIDE_LEFT"
    else:
        if part_bbox:
            measure_x = float(part_bbox["max_x"]) + float(base_offset) + lane_index * float(lane_gap)
        else:
            measure_x = max(float(top_edge["x_max"]), float(bottom_edge["x_max"])) + float(base_offset)
        projection_relation = "OUTSIDE_RIGHT"

    start_y = float(top_edge["y"])
    end_y = float(bottom_edge["y"])
    start_measure = edge_point_at_projection(top_edge, measure_x)
    end_measure = edge_point_at_projection(bottom_edge, measure_x)
    dimension_line_start = [round_float(measure_x), round_float(start_y)]
    dimension_line_end = [round_float(measure_x), round_float(end_y)]
    return {
        "id": f"HORIZONTAL_LINE_DISTANCE_{target_index:03d}",
        "type": "LINE",
        "dimension_mode": "HORIZONTAL_LINE_DISTANCE",
        "feature_role": "HORIZONTAL_LINE_DISTANCE",
        "order_strategy": strategy,
        "start_edge_id": top_edge["id"],
        "end_edge_id": bottom_edge["id"],
        "start_edge": compact_edge(top_edge),
        "end_edge": compact_edge(bottom_edge),
        "start_y": round_float(start_y),
        "end_y": round_float(end_y),
        "y_distance": round_float(value),
        "dimension_value": round_float(value),
        "dimension_angle": 90.0,
        "linear_dimension_angle": 90.0,
        "dimension_side": annotation_position,
        "annotation_position": annotation_position,
        "position_reference_edge_id": bottom_edge["id"],
        "matched_edge_id": bottom_edge["id"],
        "matched_edge_center_x": round_float(matched_edge_center_x),
        "selected_edge_center_x": round_float(matched_edge_center_x),
        "part_center_x": round_float(part_center_x),
        "annotation_position_decision": position_decision,
        "dimension_base_point": rounded_point(
            [
                measure_x,
                (start_y + end_y) / 2.0,
            ]
        ),
        "measurement_start_point": start_measure,
        "measurement_end_point": end_measure,
        "dimension_line_start_point": dimension_line_start,
        "dimension_line_end_point": dimension_line_end,
        "projection_relation": projection_relation,
        "dimension_projection": round_float(measure_x),
        "outside_dimension_projection": round_float(measure_x),
        "source_ids": top_edge["source_ids"] + bottom_edge["source_ids"],
        "annotation_instruction": format_number(value),
    }


def rejected_candidate(top_edge, bottom_edge, value, reason, nearest_value=None):
    result = {
        "start_edge_id": top_edge["id"],
        "end_edge_id": bottom_edge["id"],
        "start_y": top_edge["y"],
        "end_y": bottom_edge["y"],
        "y_distance": round_float(value),
        "reason": reason,
    }
    if nearest_value is not None:
        result["nearest_selected_dimension_value"] = round_float(nearest_value)
    return result


def edge_top_y(edge):
    values = [float(edge["y"]), float(edge["y_min"]), float(edge["y_max"])]
    if edge.get("paired_y") is not None:
        values.append(float(edge["paired_y"]))
    return max(values)


def edge_bottom_y(edge):
    values = [float(edge["y"]), float(edge["y_min"]), float(edge["y_max"])]
    if edge.get("paired_y") is not None:
        values.append(float(edge["paired_y"]))
    return min(values)


def edge_at_annotation_y(edge, annotation_y, annotation_role):
    annotated_edge = dict(edge)
    annotated_edge["y"] = round_float(annotation_y)
    annotated_edge["annotation_y_role"] = annotation_role
    if annotation_role in {"topmost_baseline", "bottommost_outermost"}:
        annotated_edge["x_min"] = edge.get("component_x_min", edge["x_min"])
        annotated_edge["x_max"] = edge.get("component_x_max", edge["x_max"])
    if (
        edge.get("paired_y") is not None
        and abs(float(edge["paired_y"]) - float(annotation_y)) <= 1e-6
        and edge.get("paired_source_ids")
    ):
        annotated_edge["selected_source_ids"] = edge["paired_source_ids"]
        annotated_edge["selected_source_id"] = edge["paired_source_ids"][0]
        annotated_edge["outer_source_id"] = edge["paired_source_ids"][0]
    return annotated_edge


def edge_center_distance(edge, part_bbox):
    center_y = part_bbox["center"][1] if part_bbox else 0.0
    return abs(float(edge["y"]) - float(center_y))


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

    def make_candidate(top_edge, bottom_edge, strategy, protected=False):
        return {
            "top_edge": top_edge,
            "bottom_edge": bottom_edge,
            "value": abs(float(top_edge["y"]) - float(bottom_edge["y"])),
            "strategy": strategy,
            "protected": protected,
        }

    def reject_candidate(candidate, reason, nearest_value=None):
        record_rejection(
            rejected_candidate(
                candidate["top_edge"],
                candidate["bottom_edge"],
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

        value_key = round_float(candidate["value"])
        for selected_candidate in selected_candidates:
            if round_float(selected_candidate["value"]) == value_key:
                reject_candidate(
                    candidate,
                    "duplicate_annotation_value",
                    nearest_value=selected_candidate["value"],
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
                candidate["bottom_edge"],
                part_bbox,
            )
            previous_center_distance = edge_center_distance(
                previous["bottom_edge"],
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
                    replaced["top_edge"],
                    replaced["bottom_edge"],
                    replaced["value"],
                    "near_duplicate_replaced_by_center_priority",
                    nearest_value=candidate["value"],
                )
            )

        selected_candidates.append(candidate)
        return True

    by_y_ascending = sorted(edge_components, key=edge_bottom_y)
    bottommost = by_y_ascending[0]
    topmost = max(edge_components, key=edge_top_y)
    baseline_edge = edge_at_annotation_y(
        topmost,
        edge_top_y(topmost),
        "topmost_baseline",
    )
    outermost_bottom_edge = edge_at_annotation_y(
        bottommost,
        edge_bottom_y(bottommost),
        "bottommost_outermost",
    )
    push_candidate(
        make_candidate(
            baseline_edge,
            outermost_bottom_edge,
            "topmost_to_bottommost_first",
            protected=True,
        )
    )

    # Keep the y-maximum edge fixed as the baseline; only the matched lower edge changes.
    for bottom_edge in reversed(
        [
            edge
            for edge in by_y_ascending
            if edge is not topmost and edge is not bottommost
        ]
    ):
        push_candidate(
            make_candidate(
                baseline_edge,
                bottom_edge,
                "fixed_topmost_baseline",
            )
        )

    selected_targets = []
    side_counts = {"left": 0, "right": 0}
    for target_index, candidate in enumerate(selected_candidates, start=1):
        (
            annotation_position,
            matched_edge_center_x,
            part_center_x,
            position_decision,
        ) = annotation_position_from_matched_edge(
            candidate["bottom_edge"],
            part_bbox,
            side_counts,
        )
        lane_index = side_counts[annotation_position]
        selected_targets.append(
            build_annotation_target(
                target_index,
                candidate["top_edge"],
                candidate["bottom_edge"],
                part_bbox=part_bbox,
                lane_index=lane_index,
                base_offset=base_offset,
                lane_gap=lane_gap,
                strategy=candidate["strategy"],
                annotation_position=annotation_position,
                matched_edge_center_x=matched_edge_center_x,
                part_center_x=part_center_x,
                position_decision=position_decision,
            )
        )
        side_counts[annotation_position] += 1

    return selected_targets, rejected, rejected_summary


def build_horizontal_line_annotations(
    cad_data,
    horizontal_tol,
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
    horizontal_line_entities = []
    white_horizontal_lines = []
    for entity in line_entities:
        line = line_to_horizontal_feature(
            entity,
            horizontal_tol=horizontal_tol,
            min_line_length=min_line_length,
            allow_missing_color=effective_allow_missing_color,
        )
        if line is not None:
            horizontal_line_entities.append(entity)
            white_horizontal_lines.append(line)

    edge_components, thickness_relations = build_edge_components(
        white_horizontal_lines,
        part_bbox=part_bbox,
        same_edge_gap=same_edge_gap,
        topology_gap=topology_gap,
        horizontal_tol=horizontal_tol,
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
    annotation_position_summary = {}
    for target in annotation_targets:
        position = target.get("annotation_position")
        annotation_position_summary[position] = annotation_position_summary.get(position, 0) + 1

    return {
        "metadata": {
            "source_metadata": cad_data.get("metadata", {}),
            "source_summary": cad_data.get("summary", {}),
            "processor": os.path.basename(__file__),
            "parameters": {
                "horizontal_tol": horizontal_tol,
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
                    "fixed_topmost_baseline_with_center_priority_stack"
                ),
                "annotation_position_strategy": (
                    "matched_edge_center_x_with_side_balance"
                ),
            },
        },
        "summary": {
            "total_entity_count": len(entities),
            "line_entity_count": len(line_entities),
            "horizontal_line_entity_count": len(horizontal_line_entities),
            "white_horizontal_line_count": len(white_horizontal_lines),
            "same_edge_component_count": len(edge_components),
            "thickness_pair_count": len(thickness_relations),
            "annotation_target_count": len(annotation_targets),
            "annotation_position_summary": annotation_position_summary,
            "rejected_candidate_count": sum(rejected_summary.values()),
            "rejected_summary": rejected_summary,
        },
        "part": {
            "bbox": part_bbox,
        },
        "collections": {
            "white_horizontal_lines": white_horizontal_lines,
            "same_edge_components": edge_components,
            "thickness_pair_relations": thickness_relations,
        },
        "horizontal_line_topology": {
            "strategy": "rule_based_thickness_pairs_closer_to_center",
            "edges": thickness_relations,
        },
        "annotation_targets": annotation_targets,
        "rejected_candidates": rejected if include_rejected else [],
    }


def parse_args():
    parser = argparse.ArgumentParser(
        description=(
            "Create horizontal line distance annotation targets from white horizontal "
            "LINE entities in parsed CAD JSON."
        )
    )
    parser.add_argument("--input", default="../Output/JSON/26-1.json", help="Input parsed CAD JSON path.")
    parser.add_argument("--output", default="../Output/JSON/26-1_h_annotations.json", help="Output annotation target JSON path.")
    parser.add_argument("--horizontal-tol", type=float, default=1e-6, help="Y tolerance for horizontal LINE detection.")
    parser.add_argument(
        "--same-edge-gap",
        type=float,
        default=1.0,
        help="Maximum y distance treated as a thickness between two horizontal line rows.",
    )
    parser.add_argument(
        "--topology-gap",
        type=float,
        default=1.0,
        help="X interval or endpoint gap used when validating direct thickness pairs.",
    )
    parser.add_argument(
        "--min-dimension",
        type=float,
        default=5.0,
        help="Pairs with y distance less than this value are not annotated.",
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
    parser.add_argument("--min-line-length", type=float, default=0.0, help="Minimum source horizontal line length.")
    parser.add_argument("--base-offset", type=float, default=5.0, help="First dimension projection offset right of the part bbox.")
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

    annotation_data = build_horizontal_line_annotations(
        cad_data,
        horizontal_tol=args.horizontal_tol,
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
        "Horizontal white lines: "
        f"{summary['white_horizontal_line_count']} -> "
        f"edge components: {summary['same_edge_component_count']} -> "
        f"annotation targets: {summary['annotation_target_count']}"
    )


if __name__ == "__main__":
    main()
