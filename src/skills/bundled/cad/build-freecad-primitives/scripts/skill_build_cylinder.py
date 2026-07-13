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


def build_cylinder_script(r, h, x, y, z, name):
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

shape = Part.makeCylinder({r}, {h})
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
    parser = argparse.ArgumentParser(description="原子动作：生成圆柱基体")
    parser.add_argument("--r", type=float, required=True, help="半径 (mm)")
    parser.add_argument("--h", type=float, required=True, help="高度 (mm)")
    parser.add_argument("--x", type=float, default=0.0, help="底圆圆心 X 坐标")
    parser.add_argument("--y", type=float, default=0.0, help="底圆圆心 Y 坐标")
    parser.add_argument("--z", type=float, default=0.0, help="底面 Z 坐标")
    parser.add_argument("--R", dest="r_upper", type=float, default=None, help=argparse.SUPPRESS)
    parser.add_argument("--H", dest="h_upper", type=float, default=None, help=argparse.SUPPRESS)
    parser.add_argument("--name", type=str, default="BasePart", help="零件在树结构中的名称")

    args = parser.parse_args()
    r = args.r_upper if args.r_upper is not None else args.r
    h = args.h_upper if args.h_upper is not None else args.h

    freecad_command = build_cylinder_script(r, h, args.x, args.y, args.z, args.name)
    result = send_to_freecad(freecad_command)

    if "Success" in result or result.strip() == "":
        print(
            f"【执行成功】: 已在 FreeCAD 中创建圆柱 '{args.name}'，"
            f"半径:{r}mm, 高度:{h}mm, X:{args.x}mm, Y:{args.y}mm, Z:{args.z}mm。"
        )
    else:
        print(f"【执行失败】: {result.strip()}")
