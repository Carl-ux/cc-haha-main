"""Apply general tolerances to prepared CAD annotation JSON."""

import argparse
import copy
import json
import os


PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), os.pardir, os.pardir, os.pardir)
)
DEFAULT_INPUT = os.path.join(PROJECT_ROOT, "Output", "JSON", "左支架体其一_hole_annotations.json")
DEFAULT_OUTPUT = os.path.join(
    PROJECT_ROOT,
    "Output",
    "JSON",
    "左支架体其一_hole_tolerance_annotations.json",
)
PLUS_MINUS = "\u00b1"
DEGREE = "\u00b0"
DIAMETER = "\u03a6"
ARC_LENGTH = "\u2322"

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
FEATURE_SCOPE_ALIASES = {
    "all": "all",
    "全部": "all",
    "所有": "all",
    "holes": "holes",
    "hole": "holes",
    "孔": "holes",
    "孔公差": "holes",
    "hole_diameters": "hole_diameters",
    "hole_diameter": "hole_diameters",
    "diameters": "hole_diameters",
    "孔径": "hole_diameters",
    "孔直径": "hole_diameters",
    "hole_locations": "hole_locations",
    "hole_location": "hole_locations",
    "孔位": "hole_locations",
    "孔位置": "hole_locations",
    "lines": "lines",
    "line": "lines",
    "线": "lines",
    "线性": "lines",
    "horizontal_lines": "horizontal_lines",
    "horizontal": "horizontal_lines",
    "水平线": "horizontal_lines",
    "水平": "horizontal_lines",
    "vertical_lines": "vertical_lines",
    "vertical": "vertical_lines",
    "垂直线": "vertical_lines",
    "垂直": "vertical_lines",
    "line_pairs": "line_pairs",
    "line_pair": "line_pairs",
    "线对": "line_pairs",
    "线距": "line_pairs",
    "arcs": "arcs",
    "arc": "arcs",
    "圆弧": "arcs",
    "弧": "arcs",
    "angular": "angular",
    "angles": "angular",
    "angle": "angular",
    "角度": "angular",
    "other": "other",
    "其他": "other",
}
LINE_FEATURE_SCOPES = {"horizontal_lines", "vertical_lines", "line_pairs"}
HOLE_FEATURE_SCOPES = {"hole_diameters", "hole_locations"}
SOURCE_ID_KEYS = (
    "source_entity_ides",
    "source_entity_ids",
    "source_ids",
    "selected_source_ids",
    "paired_source_ids",
    "entity_ids",
    "line_ids",
)
SINGLE_SOURCE_ID_KEYS = (
    "source_entity_ide",
    "source_entity_id",
    "source_id",
    "selected_source_id",
    "outer_source_id",
    "arc_id",
    "line_id",
    "start_edge_id",
    "end_edge_id",
)

GENERAL_TOLERANCE_TABLES = {
    "linear": {
        "name": "linear_dimensions",
        "unit": "mm",
        "ranges": [
            {"label": "0.5~3", "min": 0.5, "max": 3.0, "min_inclusive": True},
            {"label": ">3~6", "min": 3.0, "max": 6.0},
            {"label": ">6~30", "min": 6.0, "max": 30.0},
            {"label": ">30~120", "min": 30.0, "max": 120.0},
            {"label": ">120~400", "min": 120.0, "max": 400.0},
            {"label": ">400~1000", "min": 400.0, "max": 1000.0},
            {"label": ">1000~2000", "min": 1000.0, "max": 2000.0},
            {"label": ">2000~4000", "min": 2000.0, "max": 4000.0},
        ],
        "grades": {
            "f": [0.05, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5, None],
            "m": [0.1, 0.1, 0.2, 0.3, 0.5, 0.8, 1.2, 2.0],
            "c": [0.2, 0.3, 0.5, 0.8, 1.2, 2.0, 3.0, 4.0],
            "v": [None, 0.5, 1.0, 1.5, 2.5, 4.0, 6.0, 8.0],
        },
    },
    "radius_chamfer": {
        "name": "external_radius_and_chamfer_height",
        "unit": "mm",
        "ranges": [
            {"label": "0.5~3", "min": 0.5, "max": 3.0, "min_inclusive": True},
            {"label": ">3~6", "min": 3.0, "max": 6.0},
            {"label": ">6~30", "min": 6.0, "max": 30.0},
            {"label": ">30", "min": 30.0, "max": None},
        ],
        "grades": {
            "f": [0.2, 0.5, 1.0, 2.0],
            "m": [0.2, 0.5, 1.0, 2.0],
            "c": [0.4, 1.0, 2.0, 4.0],
            "v": [0.4, 1.0, 2.0, 4.0],
        },
    },
    "angular": {
        "name": "angular_dimensions",
        "unit": "angle",
        "range_unit": "mm",
        "ranges": [
            {"label": "~10", "min": 0.0, "max": 10.0, "min_inclusive": True},
            {"label": ">10~50", "min": 10.0, "max": 50.0},
            {"label": ">50~120", "min": 50.0, "max": 120.0},
            {"label": ">120~400", "min": 120.0, "max": 400.0},
            {"label": ">400", "min": 400.0, "max": None},
        ],
        "grades": {
            "f": [f"1{DEGREE}", "30'", "20'", "10'", "5'"],
            "m": [f"1{DEGREE}", "30'", "20'", "10'", "5'"],
            "c": [f"1{DEGREE}30'", f"1{DEGREE}", "30'", "15'", "10'"],
            "v": [f"3{DEGREE}", f"2{DEGREE}", f"1{DEGREE}", "30'", "20'"],
        },
    },
}

GRADE_ALIASES = {
    "f": "f",
    "fine": "f",
    "\u7cbe\u5bc6": "f",
    "\u7cbe\u5bc6f": "f",
    "m": "m",
    "medium": "m",
    "\u4e2d\u7b49": "m",
    "\u4e2d\u7b49m": "m",
    "c": "c",
    "coarse": "c",
    "\u7c97\u7cd9": "c",
    "\u7c97\u7cd9c": "c",
    "v": "v",
    "very_coarse": "v",
    "very-coarse": "v",
    "\u6700\u7c97": "v",
    "\u6700\u7c97v": "v",
}

TYPE_ALIASES = {
    "auto": "auto",
    "linear": "linear",
    "line": "linear",
    "length": "linear",
    "diameter": "linear",
    "circle": "linear",
    "\u7ebf\u6027": "linear",
    "\u7ebf\u6027\u5c3a\u5bf8": "linear",
    "\u957f\u5ea6": "linear",
    "\u76f4\u5f84": "linear",
    "radius": "radius_chamfer",
    "chamfer": "radius_chamfer",
    "radius_chamfer": "radius_chamfer",
    "broken_edge": "radius_chamfer",
    "fillet": "radius_chamfer",
    "r": "radius_chamfer",
    "\u5012\u5706": "radius_chamfer",
    "\u5012\u5706\u534a\u5f84": "radius_chamfer",
    "\u5012\u89d2": "radius_chamfer",
    "\u5012\u89d2\u9ad8\u5ea6": "radius_chamfer",
    "angular": "angular",
    "angle": "angular",
    "\u89d2\u5ea6": "angular",
    "\u89d2\u5ea6\u5c3a\u5bf8": "angular",
}

SOURCE_ENTITY_TYPE_TOLERANCE_TYPES = {
    "LINE": "linear",
    "LWPOLYLINE": "linear",
    "POLYLINE": "linear",
    "CIRCLE": "linear",
    "ARC": "radius_chamfer",
    "CHAMFER": "radius_chamfer",
    "ANGLE": "angular",
    "ANGULAR": "angular",
}

DIMENSION_MODE_TOLERANCE_TYPES = {
    "ARC_RADIUS": "radius_chamfer",
    "ARC_DIAMETER": "linear",
    "ARC_LENGTH": "linear",
    "ARC_CORNER_TO_TOP": "linear",
    "LINE_PAIR_DISTANCE": "linear",
    "PARALLEL_LINE_DISTANCE": "linear",
    "VERTICAL_LINE_DISTANCE": "linear",
    "HORIZONTAL_LINE_DISTANCE": "linear",
    "ANGULAR_DIMENSION": "angular",
    "ANGLE_DIMENSION": "angular",
}


def format_number(value, precision=6):
    number = round(float(value), int(precision))
    if number.is_integer():
        return str(int(number))
    return f"{number:.{int(precision)}f}".rstrip("0").rstrip(".")


def round_float(value, digits=6):
    return round(float(value), int(digits))


def normalize_grade(grade):
    key = str(grade).strip().lower()
    normalized = GRADE_ALIASES.get(key)
    if normalized is None:
        raise ValueError(f"未知公差等级: {grade}")
    return normalized


def normalize_tolerance_type(tolerance_type):
    key = str(tolerance_type).strip().lower().replace("-", "_").replace(" ", "_")
    normalized = TYPE_ALIASES.get(key)
    if normalized is None:
        raise ValueError(f"未知公差类型: {tolerance_type}")
    return normalized


def normalize_feature_scope(feature_scope):
    key = str(feature_scope).strip().lower().replace("-", "_").replace(" ", "_")
    normalized = FEATURE_SCOPE_ALIASES.get(key)
    if normalized is None:
        raise ValueError(f"未知特征范围: {feature_scope}")
    return normalized


def normalize_feature_scopes(feature_scopes):
    values = feature_scopes or ["all"]
    if isinstance(values, str):
        values = [values]

    normalized = set()
    for value in values:
        for part in str(value).replace("，", ",").split(","):
            part = part.strip()
            if part:
                normalized.add(normalize_feature_scope(part))

    if not normalized or "all" in normalized:
        return {"all"}
    if "lines" in normalized:
        normalized.remove("lines")
        normalized.update(LINE_FEATURE_SCOPES)
    return normalized


def normalize_return_type(value):
    return str(value).strip().upper().replace("-", "_").replace(" ", "_")


def range_contains(size, size_range):
    value = float(size)
    lower = size_range.get("min")
    upper = size_range.get("max")
    lower_inclusive = bool(size_range.get("min_inclusive", False))

    if lower is not None:
        if lower_inclusive:
            if value < float(lower):
                return False
        elif value <= float(lower):
            return False

    if upper is not None and value > float(upper):
        return False
    return True


def lookup_tolerance(tolerance_type, size, grade):
    tolerance_type = normalize_tolerance_type(tolerance_type)
    if tolerance_type == "auto":
        raise ValueError("auto 只能用于批量标注，不能直接查表。")

    grade = normalize_grade(grade)
    size = float(size)
    table = GENERAL_TOLERANCE_TABLES[tolerance_type]
    values = table["grades"][grade]

    for index, size_range in enumerate(table["ranges"]):
        if not range_contains(size, size_range):
            continue
        deviation = values[index]
        if deviation is None:
            raise ValueError(
                f"公差表无对应值: type={tolerance_type}, grade={grade}, "
                f"size={format_number(size)}, range={size_range['label']}"
            )

        if isinstance(deviation, str):
            deviation_text = f"{PLUS_MINUS}{deviation}"
            deviation_value = None
        else:
            deviation_text = f"{PLUS_MINUS}{format_number(deviation)}"
            deviation_value = float(deviation)

        return {
            "table": table["name"],
            "tolerance_type": tolerance_type,
            "grade": grade,
            "basic_size": round_float(size),
            "range_label": size_range["label"],
            "range_min": size_range.get("min"),
            "range_max": size_range.get("max"),
            "range_min_inclusive": bool(size_range.get("min_inclusive", False)),
            "unit": table["unit"],
            "range_unit": table.get("range_unit", table["unit"]),
            "deviation": deviation_value,
            "deviation_text": deviation_text,
        }

    raise ValueError(
        f"基本尺寸超出公差表范围: type={tolerance_type}, grade={grade}, "
        f"size={format_number(size)}"
    )


def numeric_value(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def target_numeric(target, *keys):
    for key in keys:
        value = numeric_value(target.get(key))
        if value is not None:
            return value
    return None


def unique_append(values, value):
    if value is None:
        return
    text = str(value)
    if text and text not in values:
        values.append(text)


def collect_source_ids(item):
    source_ids = []
    if not isinstance(item, dict):
        return source_ids

    for key in SOURCE_ID_KEYS:
        values = item.get(key)
        if isinstance(values, (list, tuple)):
            for value in values:
                unique_append(source_ids, value)

    for key in SINGLE_SOURCE_ID_KEYS:
        unique_append(source_ids, item.get(key))

    for nested_key in ("arc", "line", "line_a", "line_b", "start_edge", "end_edge"):
        nested = item.get(nested_key)
        if isinstance(nested, dict):
            for source_id in collect_source_ids(nested):
                unique_append(source_ids, source_id)
            unique_append(source_ids, nested.get("id"))

    return source_ids


def build_source_entity_index(data):
    index = {}

    def visit(value):
        if isinstance(value, dict):
            entity_id = value.get("id")
            entity_type = value.get("type")
            if entity_id is not None and entity_type is not None:
                return_type = normalize_return_type(entity_type)
                if return_type in SOURCE_ENTITY_TYPE_TOLERANCE_TYPES:
                    index[str(entity_id)] = value

            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(data)
    return index


def type_from_source_ids(source_ids, source_entity_index):
    matched_types = []
    for source_id in source_ids:
        entity = source_entity_index.get(str(source_id))
        if not entity:
            continue
        return_type = normalize_return_type(entity.get("type"))
        if return_type in SOURCE_ENTITY_TYPE_TOLERANCE_TYPES and return_type not in matched_types:
            matched_types.append(return_type)
    return matched_types


def tolerance_type_from_return_type(return_type):
    normalized = normalize_return_type(return_type)
    if normalized in DIMENSION_MODE_TOLERANCE_TYPES:
        return DIMENSION_MODE_TOLERANCE_TYPES[normalized]
    if normalized in SOURCE_ENTITY_TYPE_TOLERANCE_TYPES:
        return SOURCE_ENTITY_TYPE_TOLERANCE_TYPES[normalized]
    alias = TYPE_ALIASES.get(normalized.lower())
    if alias and alias != "auto":
        return alias
    return None


def normalized_dimension_mode(target):
    return str(target.get("dimension_mode", "")).strip().upper()


def classify_target_feature(target):
    mode = normalized_dimension_mode(target)
    role = normalize_return_type(target.get("feature_role", ""))
    item_type = normalize_return_type(target.get("type", ""))

    if mode.startswith("HOLE_") or role.startswith("HOLE_"):
        if "DIAMETER" in mode or "DIAMETER" in role:
            return "hole_diameters"
        return "hole_locations"
    if mode in {"HORIZONTAL_LINE_DISTANCE"} or role in {"HORIZONTAL_LINE_DISTANCE"}:
        return "horizontal_lines"
    if mode in {"VERTICAL_LINE_DISTANCE"} or role in {"VERTICAL_LINE_DISTANCE"}:
        return "vertical_lines"
    if mode in {"LINE_PAIR_DISTANCE", "PARALLEL_LINE_DISTANCE"} or role in {
        "LINE_PAIR_DISTANCE",
        "PARALLEL_LINE_DISTANCE",
    }:
        return "line_pairs"
    if mode in ARC_DIMENSION_MODES or mode.startswith("ARC_") or role.startswith("ARC_"):
        return "arcs"
    if mode in {"ANGULAR_DIMENSION", "ANGLE_DIMENSION"} or "ANGLE" in role or item_type in {
        "ANGLE",
        "ANGULAR",
    }:
        return "angular"
    return "other"


def feature_is_selected(feature, feature_scopes):
    scopes = normalize_feature_scopes(feature_scopes)
    if "all" in scopes:
        return True
    if feature in scopes:
        return True
    if feature in HOLE_FEATURE_SCOPES and "holes" in scopes:
        return True
    return False


def infer_tolerance_type(item, source_entity_index=None, parent=None):
    source_ids = collect_source_ids(item)
    if parent:
        for source_id in collect_source_ids(parent):
            unique_append(source_ids, source_id)

    explicit = item.get("tolerance_type") or item.get("general_tolerance_type")
    if explicit:
        normalized = normalize_tolerance_type(explicit)
        if normalized != "auto":
            return normalized, "explicit_tolerance_type", source_ids

    mode = normalized_dimension_mode(item)
    if mode in DIMENSION_MODE_TOLERANCE_TYPES:
        return DIMENSION_MODE_TOLERANCE_TYPES[mode], "dimension_mode", source_ids

    for key in ("return_type", "feature_return_type", "feature_role", "dimension_geometry"):
        value = item.get(key)
        if value is None:
            continue
        tolerance_type = tolerance_type_from_return_type(value)
        if tolerance_type:
            return tolerance_type, key, source_ids

    source_entity_index = source_entity_index or {}
    matched_types = type_from_source_ids(source_ids, source_entity_index)
    if matched_types:
        if "ARC" in matched_types and item.get("dimension_geometry") in {"diameter", "arc_length"}:
            return "linear", "source_entity_ids", source_ids
        return SOURCE_ENTITY_TYPE_TOLERANCE_TYPES[matched_types[0]], "source_entity_ids", source_ids

    item_type = item.get("type")
    tolerance_type = tolerance_type_from_return_type(item_type)
    if tolerance_type:
        return tolerance_type, "type", source_ids

    return "linear", "fallback_linear", source_ids


def target_basic_size(target, tolerance_type, size_field=None, override_size=None):
    if override_size is not None:
        return float(override_size)

    if size_field:
        value = numeric_value(target.get(size_field))
        if value is None:
            raise ValueError(f"{target.get('id', '<unknown>')} 缺少数值字段 {size_field}")
        return value

    if tolerance_type == "angular":
        value = target_numeric(
            target,
            "tolerance_basic_size",
            "basic_size",
            "shorter_side_length",
            "angle_leg_length",
            "leg_length",
            "length",
            "dimension_value",
            "value",
        )
    else:
        value = target_numeric(
            target,
            "tolerance_basic_size",
            "basic_size",
            "dimension_value",
            "distance",
            "x_distance",
            "y_distance",
            "radius",
            "value",
        )

    if value is None:
        raise ValueError(f"{target.get('id', '<unknown>')} 缺少可用于查表的基本尺寸。")
    return value


def strip_existing_tolerance(text):
    result = str(text)
    for marker in (PLUS_MINUS, "%%P"):
        marker_index = result.find(marker)
        if marker_index > 0:
            return result[:marker_index].rstrip()
    return result


def target_dimension_symbol(target):
    symbol = target.get("dimension_symbol")
    if symbol:
        return str(symbol)

    mode = normalized_dimension_mode(target)
    if mode == "ARC_DIAMETER":
        return DIAMETER
    if mode == "ARC_LENGTH":
        return ARC_LENGTH
    if mode == "ARC_RADIUS":
        return "SR" if target.get("is_spherical") else "R"
    return ""


def base_dimension_text(item, tolerance_type, nominal_precision, value_keys=None):
    base_text = item.get("dimension_text_base")
    if base_text:
        return strip_existing_tolerance(base_text)

    for key in ("dimension_text", "annotation_instruction", "text"):
        text = item.get(key)
        if text:
            return strip_existing_tolerance(text)

    value_keys = value_keys or ("dimension_value", "distance", "x_distance", "y_distance", "radius", "value")
    value = target_numeric(item, *value_keys)
    if value is None:
        return ""

    symbol = target_dimension_symbol(item)
    text = f"{symbol}{format_number(value, nominal_precision)}"
    if tolerance_type == "angular" and DEGREE not in text and "'" not in text:
        text = f"{text}{DEGREE}"
    return text


def build_dimension_text(item, tolerance, nominal_precision, value_keys=None):
    base_text = base_dimension_text(
        item,
        tolerance["tolerance_type"],
        nominal_precision=nominal_precision,
        value_keys=value_keys,
    )
    return f"{base_text}{tolerance['deviation_text']}"


def target_is_selected(target, target_ids):
    if not target_ids:
        return True
    target_id = target.get("id")
    return target_id is not None and str(target_id) in target_ids


def missing_result(item, error, policy):
    if policy == "error":
        raise error
    if policy == "warn":
        item["general_tolerance_error"] = str(error)
    return {
        "id": item.get("id"),
        "error": str(error),
    }


def resolve_effective_tolerance_type(requested_type, item, source_entity_index, parent=None):
    requested_type = normalize_tolerance_type(requested_type)
    if requested_type != "auto":
        return requested_type, "requested_type", collect_source_ids(item)
    return infer_tolerance_type(item, source_entity_index=source_entity_index, parent=parent)


def apply_tolerance_to_item(
    item,
    tolerance_type,
    grade,
    source_entity_index,
    parent=None,
    size_field=None,
    override_size=None,
    nominal_precision=3,
    missing_policy="warn",
    value_keys=None,
):
    try:
        effective_type, inferred_from, source_ids = resolve_effective_tolerance_type(
            tolerance_type,
            item,
            source_entity_index,
            parent=parent,
        )
        size = target_basic_size(
            item,
            effective_type,
            size_field=size_field,
            override_size=override_size,
        )
        tolerance = lookup_tolerance(effective_type, size, grade)
    except ValueError as error:
        return None, missing_result(item, error, missing_policy)

    dimension_text = build_dimension_text(
        item,
        tolerance,
        nominal_precision=nominal_precision,
        value_keys=value_keys,
    )
    tolerance["inferred_from"] = inferred_from
    tolerance["source_entity_ids"] = source_ids
    item["dimension_text_base"] = strip_existing_tolerance(
        base_dimension_text(item, tolerance["tolerance_type"], nominal_precision, value_keys=value_keys)
    )
    item["dimension_text"] = dimension_text
    item["annotation_instruction"] = dimension_text
    item["tolerance_annotation_value"] = dimension_text
    item["general_tolerance"] = tolerance
    return item, None


def apply_tolerance_to_target(
    target,
    tolerance_type,
    grade,
    source_entity_index,
    target_ids=None,
    size_field=None,
    override_size=None,
    nominal_precision=3,
    missing_policy="warn",
):
    if not target_is_selected(target, target_ids):
        return None, None
    return apply_tolerance_to_item(
        target,
        tolerance_type=tolerance_type,
        grade=grade,
        source_entity_index=source_entity_index,
        size_field=size_field,
        override_size=override_size,
        nominal_precision=nominal_precision,
        missing_policy=missing_policy,
    )


def diameter_item(annotation, diameter, index):
    return {
        "id": f"{annotation.get('id', 'annotation')}_diameter_{index + 1:03d}",
        "type": "CIRCLE",
        "dimension_mode": "HOLE_DIAMETER",
        "dimension_symbol": DIAMETER,
        "dimension_value": diameter,
        "source_entity_ids": collect_source_ids(annotation),
    }


def apply_tolerance_to_annotation(
    annotation,
    tolerance_type,
    grade,
    source_entity_index,
    size_field=None,
    override_size=None,
    nominal_precision=3,
    missing_policy="warn",
    feature_scopes=None,
):
    updated_count = 0
    filtered_count = 0
    skipped = []

    for dimension_index, dimension in enumerate(annotation.get("dimensions", []), start=1):
        if not feature_is_selected("hole_locations", feature_scopes):
            filtered_count += 1
            continue
        dimension.setdefault("id", f"{annotation.get('id', 'annotation')}_dimension_{dimension_index:03d}")
        dimension.setdefault("dimension_mode", "HOLE_LOCATION_DISTANCE")
        updated, missing = apply_tolerance_to_item(
            dimension,
            tolerance_type=tolerance_type,
            grade=grade,
            source_entity_index=source_entity_index,
            parent=annotation,
            size_field=size_field,
            override_size=override_size,
            nominal_precision=nominal_precision,
            missing_policy=missing_policy,
            value_keys=("value", "dimension_value", "distance"),
        )
        if updated is not None:
            updated_count += 1
        if missing is not None:
            skipped.append(missing)

    diameter_texts = []
    diameter_tolerances = []
    for index, diameter in enumerate(annotation.get("diameters") or []):
        if not feature_is_selected("hole_diameters", feature_scopes):
            filtered_count += 1
            continue
        item = diameter_item(annotation, diameter, index)
        updated, missing = apply_tolerance_to_item(
            item,
            tolerance_type=tolerance_type,
            grade=grade,
            source_entity_index=source_entity_index,
            parent=annotation,
            size_field=None,
            override_size=override_size,
            nominal_precision=nominal_precision,
            missing_policy=missing_policy,
        )
        if updated is not None:
            updated_count += 1
            diameter_texts.append(updated["dimension_text"])
            diameter_tolerances.append(updated["general_tolerance"])
        if missing is not None:
            skipped.append(missing)

    if diameter_texts:
        annotation["diameter_texts"] = diameter_texts
        annotation["diameter_text"] = " / ".join(diameter_texts)
        annotation["diameter_tolerances"] = diameter_tolerances

    return updated_count, skipped, filtered_count


def apply_tolerances(
    annotation_data,
    tolerance_type,
    grade,
    target_ids=None,
    size_field=None,
    override_size=None,
    nominal_precision=3,
    missing_policy="warn",
    apply_to="all",
    feature_scopes=None,
):
    result = copy.deepcopy(annotation_data)
    source_entity_index = build_source_entity_index(result)
    target_id_set = {str(item) for item in target_ids or []}
    selected_feature_scopes = normalize_feature_scopes(feature_scopes)
    updated_count = 0
    filtered_count = 0
    feature_counts = {}
    skipped = []

    if apply_to in {"all", "targets"}:
        targets = result.get("annotation_targets", [])
        if not isinstance(targets, list):
            raise ValueError("输入 JSON 中的 annotation_targets 必须是列表。")
        for target in targets:
            feature = classify_target_feature(target)
            feature_counts[feature] = feature_counts.get(feature, 0) + 1
            if not feature_is_selected(feature, selected_feature_scopes):
                filtered_count += 1
                continue
            updated, missing = apply_tolerance_to_target(
                target,
                tolerance_type=tolerance_type,
                grade=grade,
                source_entity_index=source_entity_index,
                target_ids=target_id_set,
                size_field=size_field,
                override_size=override_size,
                nominal_precision=nominal_precision,
                missing_policy=missing_policy,
            )
            if updated is not None:
                updated_count += 1
            if missing is not None:
                skipped.append(missing)

    if apply_to in {"all", "annotations"}:
        annotations = result.get("annotations", [])
        if not isinstance(annotations, list):
            raise ValueError("输入 JSON 中的 annotations 必须是列表。")
        for annotation in annotations:
            feature_counts["hole_annotations"] = feature_counts.get("hole_annotations", 0) + 1
            count, annotation_skipped, annotation_filtered = apply_tolerance_to_annotation(
                annotation,
                tolerance_type=tolerance_type,
                grade=grade,
                source_entity_index=source_entity_index,
                size_field=size_field,
                override_size=override_size,
                nominal_precision=nominal_precision,
                missing_policy=missing_policy,
                feature_scopes=selected_feature_scopes,
            )
            updated_count += count
            filtered_count += annotation_filtered
            skipped.extend(annotation_skipped)

    metadata = result.setdefault("metadata", {})
    metadata["general_tolerance_annotation"] = {
        "processor": os.path.basename(__file__),
        "input_role": "prepared_annotation_json",
        "output_role": "annotation_json_only",
        "tolerance_type": normalize_tolerance_type(tolerance_type),
        "grade": normalize_grade(grade),
        "apply_to": apply_to,
        "feature_scopes": sorted(selected_feature_scopes),
        "detected_feature_counts": feature_counts,
        "source_id_keys": list(SOURCE_ID_KEYS),
        "single_source_id_keys": list(SINGLE_SOURCE_ID_KEYS),
        "source_entity_index_count": len(source_entity_index),
        "size_field": size_field,
        "override_size": override_size,
        "nominal_precision": int(nominal_precision),
        "updated_item_count": updated_count,
        "filtered_item_count": filtered_count,
        "skipped_item_count": len(skipped),
    }
    if skipped:
        metadata["general_tolerance_annotation"]["skipped_items"] = skipped

    return result, {
        "updated_item_count": updated_count,
        "filtered_item_count": filtered_count,
        "skipped_item_count": len(skipped),
        "skipped_items": skipped,
        "source_entity_index_count": len(source_entity_index),
        "feature_scopes": sorted(selected_feature_scopes),
        "detected_feature_counts": feature_counts,
    }


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_json(data, path):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)


def print_lookup(tolerance_type, size, grade):
    tolerance = lookup_tolerance(tolerance_type, size, grade)
    print(f"table: {tolerance['table']}")
    print(f"type: {tolerance['tolerance_type']}")
    print(f"grade: {tolerance['grade']}")
    print(f"basic_size: {format_number(tolerance['basic_size'])}")
    print(f"range: {tolerance['range_label']}")
    print(f"deviation: {tolerance['deviation_text']}")


def parse_args():
    parser = argparse.ArgumentParser(
        description="读取已整理标注 JSON，按源图元 ID/返回类型匹配公差表并补充标注值，输出仍为 JSON。"
    )
    parser.add_argument("--input", default=DEFAULT_INPUT, help="已整理标注 JSON 输入路径。")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="补充公差后的 JSON 输出路径。")
    parser.add_argument(
        "--tolerance-type",
        default="auto",
        help="公差类型：auto、linear、radius_chamfer、angular；auto 会根据源图元 ID/返回类型推断。",
    )
    parser.add_argument("--grade", default="m", help="公差等级：f、m、c、v。")
    parser.add_argument("--size", type=float, default=None, help="只查表时使用；批量处理时会覆盖每个标注的尺寸。")
    parser.add_argument("--target-ids", nargs="*", default=None, help="仅处理指定 annotation_target id。")
    parser.add_argument("--size-field", default=None, help="指定 JSON 字段作为基本尺寸。")
    parser.add_argument("--nominal-precision", type=int, default=3, help="没有原始标注文本时的基本尺寸精度。")
    parser.add_argument(
        "--missing-policy",
        choices=("warn", "skip", "error"),
        default="warn",
        help="标注项无法查表时的处理方式。",
    )
    parser.add_argument(
        "--apply-to",
        choices=("all", "targets", "annotations"),
        default="all",
        help="处理范围：annotation_targets、annotations 或两者。",
    )
    parser.add_argument(
        "--feature-scope",
        "--features",
        nargs="+",
        default=["all"],
        help=(
            "只处理指定业务特征，可组合：holes、hole_diameters、hole_locations、"
            "horizontal_lines、vertical_lines、line_pairs、arcs、angular、all。"
        ),
    )
    parser.add_argument(
        "--lookup-only",
        action="store_true",
        help="仅按 --tolerance-type/--size/--grade 查表，不读写 JSON。",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    if args.lookup_only:
        if args.size is None:
            raise SystemExit("--lookup-only 需要同时提供 --size。")
        print_lookup(args.tolerance_type, args.size, args.grade)
        return

    annotation_data = load_json(args.input)
    updated_data, summary = apply_tolerances(
        annotation_data,
        tolerance_type=args.tolerance_type,
        grade=args.grade,
        target_ids=args.target_ids,
        size_field=args.size_field,
        override_size=args.size,
        nominal_precision=args.nominal_precision,
        missing_policy=args.missing_policy,
        apply_to=args.apply_to,
        feature_scopes=args.feature_scope,
    )
    save_json(updated_data, args.output)

    print(f"JSON 输入: {args.input}")
    print(f"JSON 输出: {args.output}")
    print(f"源图元索引: {summary['source_entity_index_count']} 个")
    print(f"特征范围: {', '.join(summary['feature_scopes'])}")
    print(f"补充标注项: {summary['updated_item_count']} 个")
    print(f"按特征过滤项: {summary['filtered_item_count']} 个")
    print(f"跳过标注项: {summary['skipped_item_count']} 个")
    for skipped in summary["skipped_items"]:
        print(f"跳过 {skipped.get('id')}: {skipped['error']}")


if __name__ == "__main__":
    main()
