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
        return f"Error: 连接失败。{str(e)}"

def build_assembly_script(part_name, x, y, z, rz, mode):
    return f"""
import FreeCAD as App
import FreeCADGui as Gui

doc = App.activeDocument()
if not doc:
    print("Error: 找不到活动文档。")
else:
    obj = doc.getObject("{part_name}")

    if not obj:
        for item in doc.Objects:
            if item.Label == "{part_name}":
                obj = item
                break

    if obj:
        if "{mode}" == "translate_shape_to":
            bbox = obj.Shape.BoundBox
            current = App.Vector(
                (bbox.XMin + bbox.XMax) / 2.0,
                (bbox.YMin + bbox.YMax) / 2.0,
                bbox.ZMin,
            )
            delta = App.Vector({x}, {y}, {z}) - current
            obj.Shape.translate(delta)
            if {rz}:
                bbox = obj.Shape.BoundBox
                center = App.Vector(
                    (bbox.XMin + bbox.XMax) / 2.0,
                    (bbox.YMin + bbox.YMax) / 2.0,
                    (bbox.ZMin + bbox.ZMax) / 2.0,
                )
                obj.Shape.rotate(center, App.Vector(0, 0, 1), {rz})
            obj.Placement = App.Placement()
        else:
            # 修改零件的三维绝对坐标 (Placement)
            obj.Placement.Base = App.Vector({x}, {y}, {z})
            obj.Placement.Rotation = App.Rotation(App.Vector(0, 0, 1), {rz})
        doc.recompute()
        try:
            Gui.ActiveDocument.ActiveView.fitAll()
        except:
            pass
        print("Success")
    else:
        print("Error: 找不到名为 {part_name} 的零件。")
"""

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="原子动作：装配零件定位")
    parser.add_argument("--name", type=str, required=True, help="要移动的零件名称")
    parser.add_argument("--x", type=float, default=0.0)
    parser.add_argument("--y", type=float, default=0.0)
    parser.add_argument("--z", type=float, default=0.0)
    parser.add_argument("--rz", type=float, default=0.0, help="绕 Z 轴旋转角度，单位为度")
    parser.add_argument("--mode", choices=["placement", "translate_shape_to"], default="placement", help="定位语义")

    args = parser.parse_args()
    res = send_to_freecad(build_assembly_script(args.name, args.x, args.y, args.z, args.rz, args.mode))
    if "Success" in res or res.strip() == "":
        print(f"【装配成功】: 已将零件 '{args.name}' 移动至坐标 ({args.x}, {args.y}, {args.z})，绕 Z 轴旋转 {args.rz}°。")
    else:
        print(f"【装配失败】: {res}")
