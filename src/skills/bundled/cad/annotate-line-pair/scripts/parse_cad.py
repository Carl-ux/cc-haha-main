import argparse
import json
import os
import ezdxf


ACI_COLOR_NAMES = {
    0: "byblock",
    1: "red",
    2: "yellow",
    3: "green",
    4: "cyan",
    5: "blue",
    6: "magenta",
    7: "white",
    8: "gray",
    9: "light_gray",
    256: "bylayer",
}


def aci_color_name(color_index):
    try:
        color_index = int(color_index)
    except (TypeError, ValueError):
        return None
    return ACI_COLOR_NAMES.get(abs(color_index), f"aci_{abs(color_index)}")


def int_to_rgb(true_color):
    if true_color is None:
        return None
    true_color = int(true_color)
    return [
        (true_color >> 16) & 255,
        (true_color >> 8) & 255,
        true_color & 255,
    ]


def extract_color_info(entity, doc):
    raw_aci = int(entity.dxf.color)
    layer_name = entity.dxf.layer
    layer_aci = None
    if layer_name in doc.layers:
        layer_aci = int(doc.layers.get(layer_name).dxf.color)

    if raw_aci == 256 and layer_aci is not None:
        effective_aci = abs(layer_aci)
        color_source = "BYLAYER"
    elif raw_aci == 0 and layer_aci is not None:
        effective_aci = abs(layer_aci)
        color_source = "BYBLOCK_LAYER_FALLBACK"
    else:
        effective_aci = abs(raw_aci)
        color_source = "ENTITY"

    true_color = entity.dxf.true_color if entity.dxf.hasattr("true_color") else None
    layer_true_color = None
    if layer_name in doc.layers:
        layer = doc.layers.get(layer_name)
        layer_true_color = layer.dxf.true_color if layer.dxf.hasattr("true_color") else None

    effective_true_color = true_color
    if effective_true_color is None and raw_aci == 256:
        effective_true_color = layer_true_color

    return {
        "aci_color": raw_aci,
        "color": raw_aci,
        "color_name": aci_color_name(raw_aci),
        "layer_aci_color": layer_aci,
        "layer_color_name": aci_color_name(layer_aci),
        "effective_aci_color": effective_aci,
        "effective_color_name": aci_color_name(effective_aci),
        "color_source": color_source,
        "true_color": true_color,
        "true_color_rgb": int_to_rgb(true_color),
        "layer_true_color": layer_true_color,
        "layer_true_color_rgb": int_to_rgb(layer_true_color),
        "effective_true_color": effective_true_color,
        "effective_true_color_rgb": int_to_rgb(effective_true_color),
    }


def extract_geometry_and_topology(dxf_path):
    try:
        doc = ezdxf.readfile(dxf_path)
        msp = doc.modelspace()
    except Exception as e:
        print(f"读取 DXF 文件失败: {e}")
        return None

    cad_data = {
        "metadata": {
            "filename": os.path.basename(dxf_path),
            "version": doc.dxfversion
        },
        "summary": {
            "lines": 0,
            "circles": 0,
            "arcs": 0,
            "lwpolylines": 0,
        },
        "entities": [],
        "topology": []  # 预留给GNN的拓扑边关系
    }

    # 遍历模型空间中的实体
    for entity in msp:
        entity_info = {
            "id": entity.dxf.handle,
            "type": entity.dxftype(),
            "layer": entity.dxf.layer,
        }
        entity_info.update(extract_color_info(entity, doc))

        # 根据不同图元提取关键几何特征
        if entity.dxftype() == 'LINE':
            cad_data["summary"]["lines"] += 1
            entity_info["start_point"] = [entity.dxf.start.x, entity.dxf.start.y]
            entity_info["end_point"] = [entity.dxf.end.x, entity.dxf.end.y]

        elif entity.dxftype() == 'CIRCLE':
            cad_data["summary"]["circles"] += 1
            entity_info["center"] = [entity.dxf.center.x, entity.dxf.center.y]
            entity_info["radius"] = entity.dxf.radius

        elif entity.dxftype() == 'ARC':
            cad_data["summary"]["arcs"] += 1
            entity_info["center"] = [entity.dxf.center.x, entity.dxf.center.y]
            entity_info["radius"] = entity.dxf.radius
            entity_info["start_angle"] = entity.dxf.start_angle
            entity_info["end_angle"] = entity.dxf.end_angle

        elif entity.dxftype() == 'LWPOLYLINE':
            cad_data["summary"]["lwpolylines"] += 1
            entity_info["vertices"] = [
                [float(point[0]), float(point[1])]
                for point in entity.get_points("xy")
            ]
            entity_info["closed"] = bool(entity.closed)

        elif entity.dxftype() in ['TEXT', 'MTEXT']:
            entity_info["insert"] = [entity.dxf.insert.x, entity.dxf.insert.y]
            entity_info["text"] = entity.text if hasattr(entity, 'text') else entity.plain_text()

        # 仅保留我们关心的特征图元
        if "start_point" in entity_info or "center" in entity_info or "vertices" in entity_info or "text" in entity_info:
            cad_data["entities"].append(entity_info)

    # Optional extension point for endpoint-distance topology construction.
    # 例如：计算两根LINE的端点距离，如果小于阈值，则在 topology 列表中添加一条边 [id1, id2]

    return cad_data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CAD图纸几何与拓扑解析技能")
    parser.add_argument("--input", type=str, required=False, default="../data/DXF/1111.dxf", help="输入DXF图纸路径")
    parser.add_argument("--output", type=str, required=False, default="../Output/JSON/1111.json", help="输出JSON文件路径")
    args = parser.parse_args()

    print(f"开始解析图纸: {args.input}")
    parsed_data = extract_geometry_and_topology(args.input)

    if parsed_data:
        os.makedirs(os.path.dirname(args.output) or '.', exist_ok=True)
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(parsed_data, f, ensure_ascii=False, indent=4)

        summary = parsed_data["summary"]
        print(
            f"图纸统计: 包含 {summary['lines']} 条线, {summary['circles']} 个圆, "
            f"{summary['arcs']} 个弧, {summary['lwpolylines']} 条多段线。"
        )
        print(f"解析成功，结果已保存至: {args.output}")
    else:
        print("解析失败。")
