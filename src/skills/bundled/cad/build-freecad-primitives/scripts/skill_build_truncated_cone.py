import argparse
import socket


def send_to_freecad(code):
    try:
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client.connect(("127.0.0.1", 10430))
        client.send(code.encode("utf-8"))
        response = client.recv(4096).decode("utf-8")
        client.close()
        return response
    except Exception as e:
        return f"Error: 无法连接至 FreeCAD 宏服务器。错误信息: {str(e)}"


def build_cone_script(r1, r2, h, x, y, z, name):
    return f"""
import FreeCAD as App
import Part
import FreeCADGui as Gui

doc = App.activeDocument()
if not doc:
    doc = App.newDocument("Master_Agent_Workspace")

old_obj = doc.getObject("{name}")
if old_obj:
    doc.removeObject("{name}")

shape = Part.makeCone({r1}, {r2}, {h})
shape.translate(App.Vector({x}, {y}, {z}))
obj = doc.addObject("Part::Feature", "{name}")
obj.Shape = shape
obj.Label = "{name}"

doc.recompute()

try:
    Gui.ActiveDocument.ActiveView.viewIsometric()
    Gui.ActiveDocument.ActiveView.fitAll()
except:
    pass

print("Success")
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="原子动作：生成圆台/圆锥基体 (Truncated Cone)")
    parser.add_argument("--r1", type=float, required=True, help="底面半径 (Z=0 处)")
    parser.add_argument("--r2", type=float, required=True, help="顶面半径 (Z=h 处)")
    parser.add_argument("--h", type=float, required=True, help="高度 (mm)")
    parser.add_argument("--x", type=float, default=0.0, help="底面圆心 X 坐标")
    parser.add_argument("--y", type=float, default=0.0, help="底面圆心 Y 坐标")
    parser.add_argument("--z", type=float, default=0.0, help="底面 Z 坐标")
    parser.add_argument("--name", type=str, default="TruncatedCone", help="零件在树结构中的名称")

    args = parser.parse_args()

    if args.r1 < 0 or args.r2 < 0 or args.h <= 0:
        print("【执行失败】: 逻辑错误，半径不能为负数，高度必须大于0。")
    else:
        freecad_command = build_cone_script(args.r1, args.r2, args.h, args.x, args.y, args.z, args.name)
        result = send_to_freecad(freecad_command)

        if "Success" in result or result.strip() == "":
            print(
                f"【执行成功】: 已创建圆台 '{args.name}'，"
                f"底半径:{args.r1}mm, 顶半径:{args.r2}mm, 高度:{args.h}mm, "
                f"X:{args.x}mm, Y:{args.y}mm, Z:{args.z}mm。"
            )
        else:
            print(f"【执行失败】: {result.strip()}")
