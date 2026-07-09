import argparse
import os

import ezdxf
from ezdxf import bbox
from ezdxf.addons import Importer
from ezdxf.math import Matrix44


PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
DEFAULT_FIRST_INPUT = os.path.join(PROJECT_ROOT, "data", "DXF", "26.dxf")
DEFAULT_SECOND_INPUT = os.path.join(PROJECT_ROOT, "data", "DXF", "26-1.dxf")
DEFAULT_OUTPUT = os.path.join(PROJECT_ROOT, "Output", "DXF", "merged.dxf")


def bbox_to_dict(box):
    if not box.has_data:
        return None
    return {
        "min_x": float(box.extmin.x),
        "max_x": float(box.extmax.x),
        "min_y": float(box.extmin.y),
        "max_y": float(box.extmax.y),
        "width": float(box.extmax.x - box.extmin.x),
        "height": float(box.extmax.y - box.extmin.y),
        "center": [
            float((box.extmin.x + box.extmax.x) / 2.0),
            float((box.extmin.y + box.extmax.y) / 2.0),
        ],
    }


def modelspace_bbox(doc):
    return bbox_to_dict(bbox.extents(doc.modelspace()))


def calculate_second_offset(first_bbox, second_bbox, layout, gap, dx, dy):
    layout = str(layout).lower()
    if layout == "overlay":
        return 0.0, 0.0
    if layout == "custom":
        return float(dx), float(dy)

    if first_bbox is None or second_bbox is None:
        return 0.0, 0.0

    if layout == "right":
        return (
            float(first_bbox["max_x"]) + float(gap) - float(second_bbox["min_x"]),
            0.0,
        )
    if layout == "left":
        return (
            float(first_bbox["min_x"]) - float(gap) - float(second_bbox["max_x"]),
            0.0,
        )
    if layout == "top":
        return (
            0.0,
            float(first_bbox["max_y"]) + float(gap) - float(second_bbox["min_y"]),
        )
    if layout == "bottom":
        return (
            0.0,
            float(first_bbox["min_y"]) - float(gap) - float(second_bbox["max_y"]),
        )

    raise ValueError(f"未知布局方式: {layout}")


def transform_entities(entities, dx, dy):
    if abs(float(dx)) <= 1e-12 and abs(float(dy)) <= 1e-12:
        return

    matrix = Matrix44.translate(float(dx), float(dy), 0.0)
    for entity in entities:
        try:
            entity.transform(matrix)
        except (AttributeError, ezdxf.DXFError) as error:
            raise ValueError(
                f"无法平移实体 {entity.dxftype()}({entity.dxf.handle}): {error}"
            ) from error


def import_second_modelspace(first_doc, second_doc, dx=0.0, dy=0.0):
    target_msp = first_doc.modelspace()
    existing_handles = {entity.dxf.handle for entity in target_msp}

    importer = Importer(second_doc, first_doc)
    importer.import_modelspace()
    importer.finalize()

    imported_entities = [
        entity
        for entity in target_msp
        if entity.dxf.handle not in existing_handles
    ]
    transform_entities(imported_entities, dx, dy)
    return imported_entities


def merge_dxf_files(
    first_input,
    second_input,
    output,
    layout="overlay",
    gap=20.0,
    dx=0.0,
    dy=0.0,
):
    first_doc = ezdxf.readfile(first_input)
    second_doc = ezdxf.readfile(second_input)

    first_bbox = modelspace_bbox(first_doc)
    second_bbox = modelspace_bbox(second_doc)
    offset_x, offset_y = calculate_second_offset(
        first_bbox,
        second_bbox,
        layout=layout,
        gap=gap,
        dx=dx,
        dy=dy,
    )

    imported_entities = import_second_modelspace(
        first_doc,
        second_doc,
        dx=offset_x,
        dy=offset_y,
    )
    merged_bbox = modelspace_bbox(first_doc)

    os.makedirs(os.path.dirname(output) or ".", exist_ok=True)
    first_doc.saveas(output)

    return {
        "first_input": first_input,
        "second_input": second_input,
        "output": output,
        "layout": layout,
        "gap": float(gap),
        "second_offset": [offset_x, offset_y],
        "first_entity_count": len(first_doc.modelspace()) - len(imported_entities),
        "second_imported_entity_count": len(imported_entities),
        "merged_entity_count": len(first_doc.modelspace()),
        "first_bbox": first_bbox,
        "second_bbox": second_bbox,
        "merged_bbox": merged_bbox,
    }


def format_bbox(box):
    if box is None:
        return "<empty>"
    return (
        f"min=({box['min_x']:.3f}, {box['min_y']:.3f}), "
        f"max=({box['max_x']:.3f}, {box['max_y']:.3f})"
    )


def parse_args():
    parser = argparse.ArgumentParser(description="合并两个 DXF 文件到一个输出 DXF。")
    parser.add_argument("--first", default='../Output/DXF/26_annotations.dxf', help="第一个 DXF，作为输出底图。")
    parser.add_argument("--second", default='../Output/DXF/26-1_annotations.dxf', help="第二个 DXF，会导入到第一个 DXF。")
    parser.add_argument("--output", default='../Output/DXF/26_total_annotations.dxf', help="合并后的 DXF 输出路径。")
    parser.add_argument(
        "--layout",
        choices=("overlay", "right", "left", "top", "bottom", "custom"),
        default="overlay",
        help="第二个 DXF 的摆放方式；overlay 保留原坐标，custom 使用 --dx/--dy。",
    )
    parser.add_argument("--gap", type=float, default=20.0, help="right/left/top/bottom 自动摆放时的间距。")
    parser.add_argument("--dx", type=float, default=0.0, help="custom 布局下第二个 DXF 的 X 平移量。")
    parser.add_argument("--dy", type=float, default=0.0, help="custom 布局下第二个 DXF 的 Y 平移量。")
    return parser.parse_args()


def main():
    args = parse_args()
    summary = merge_dxf_files(
        first_input=args.first,
        second_input=args.second,
        output=args.output,
        layout=args.layout,
        gap=args.gap,
        dx=args.dx,
        dy=args.dy,
    )

    print(f"第一个 DXF: {summary['first_input']}")
    print(f"第二个 DXF: {summary['second_input']}")
    print(f"输出 DXF: {summary['output']}")
    print(f"布局方式: {summary['layout']}")
    print(f"第二个 DXF 平移: dx={summary['second_offset'][0]:.6f}, dy={summary['second_offset'][1]:.6f}")
    print(
        "实体数量: "
        f"{summary['first_entity_count']} + "
        f"{summary['second_imported_entity_count']} -> "
        f"{summary['merged_entity_count']}"
    )
    print(f"第一个包围盒: {format_bbox(summary['first_bbox'])}")
    print(f"第二个包围盒: {format_bbox(summary['second_bbox'])}")
    print(f"合并后包围盒: {format_bbox(summary['merged_bbox'])}")


if __name__ == "__main__":
    main()
