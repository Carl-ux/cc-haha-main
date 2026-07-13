import socket
import argparse

def send_to_freecad(code):
    try:
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client.connect(('127.0.0.1', 10430))
        client.send(code.encode('utf-8'))
        response = client.recv(4096).decode('utf-8')
        client.close()
        return response
    except Exception as e:
        return f"Error: 无法连接至 FreeCAD。{str(e)}"

def build_chamfer_script(part_name, radius, strategy, name):
    return f"""
import FreeCAD as App
import Part
import FreeCADGui as Gui

doc = App.activeDocument()
if not doc:
    print("Error: 找不到活动文档")
else:
    old_obj = doc.getObject("{name}")
    if old_obj:
        doc.removeObject("{name}")

    base_obj = doc.getObject("{part_name}")
    if not base_obj:
        # 降级策略：遍历当前文档，通过显示的 Label 寻找
        for obj in doc.Objects:
            if obj.Label == "{part_name}":
                base_obj = obj
                break

    if not base_obj:
        print("Error: 找不到基准零件 '{part_name}' (尝试了 Name 和 Label 匹配均失败)")
    else:
        shape = base_obj.Shape.copy()
        shape.Placement = base_obj.Placement.multiply(shape.Placement)
        edges_to_modify = []

        # --- 具身几何特征筛选逻辑 ---
        if "{strategy}" == "all":
            edges_to_modify = shape.Edges
        else:
            bbox = shape.BoundBox
            z_max = bbox.ZMax
            z_min = bbox.ZMin

            for edge in shape.Edges:
                if edge.Curve:
                    try:
                        # 取边缘中点进行位置判断
                        mid_param = (edge.FirstParameter + edge.LastParameter) / 2.0
                        mid_point = edge.valueAt(mid_param)

                        if "{strategy}" == "top" and abs(mid_point.z - z_max) < 1e-3:
                            edges_to_modify.append(edge)
                        elif "{strategy}" == "bottom" and abs(mid_point.z - z_min) < 1e-3:
                            edges_to_modify.append(edge)
                        elif "{strategy}" == "top_and_bottom" and (
                            abs(mid_point.z - z_max) < 1e-3 or abs(mid_point.z - z_min) < 1e-3
                        ):
                            edges_to_modify.append(edge)
                        elif "{strategy}" == "vertical":
                            # 垂直边：起点和终点的 X, Y 坐标相同
                            v1 = edge.Vertexes[0].Point
                            v2 = edge.Vertexes[-1].Point
                            if abs(v1.x - v2.x) < 1e-3 and abs(v1.y - v2.y) < 1e-3:
                                edges_to_modify.append(edge)
                    except:
                        pass

        if not edges_to_modify:
            print("Error: 筛选策略 '{strategy}' 未找到匹配的边。")
        else:
            try:
                # 执行拓扑倒角
                new_shape = shape.makeChamfer({radius}, edges_to_modify)

                obj = doc.addObject("Part::Feature", "{name}")
                obj.Shape = new_shape
                obj.Label = "{name}"
                obj.Placement = App.Placement()

                # 继承颜色并隐藏原零件
                if base_obj.ViewObject and obj.ViewObject:
                    obj.ViewObject.ShapeColor = base_obj.ViewObject.ShapeColor
                base_obj.Visibility = False

                doc.recompute()
                print("Success")
            except Exception as e:
                print("Error: 倒角失败，可能倒角半径过大导致拓扑相交 - " + str(e))
"""

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="原子动作：拓扑倒角")
    parser.add_argument("--part", type=str, required=True, help="要倒角的原零件名称")
    parser.add_argument("--radius", type=float, required=True, help="倒角距离/半径 (mm)")
    parser.add_argument("--strategy", type=str, choices=['all', 'top', 'bottom', 'top_and_bottom', 'vertical'], default='top', help="寻边策略")
    parser.add_argument("--name", type=str, required=True, help="生成的新零件名称")

    args = parser.parse_args()
    res = send_to_freecad(build_chamfer_script(args.part, args.radius, args.strategy, args.name))

    if "Success" in res or res.strip() == "":
        print(f"【执行成功】: 已对 '{args.part}' 的 {args.strategy} 边缘执行 {args.radius}mm 倒角，生成 '{args.name}'。")
    else:
        print(f"【执行失败】: {res.strip()}")
