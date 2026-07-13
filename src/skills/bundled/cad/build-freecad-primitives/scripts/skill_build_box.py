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
        return f"Error: 无法连接至 FreeCAD。{str(e)}"


def build_box_script(L, W, H, x, y, z, name):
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

base_box = Part.makeBox({L}, {W}, {H})
# 统一采用“以零件几何中心对齐到 (x, y)，底面落在 z” 的绝对定位语义。
base_box.translate(App.Vector({x} - {L}/2.0, {y} - {W}/2.0, {z}))

obj = doc.addObject("Part::Feature", "{name}")
obj.Shape = base_box
obj.Label = "{name}"

if obj.ViewObject:
    obj.ViewObject.ShapeColor = (0.75, 0.75, 0.75)

doc.recompute()
try:
    Gui.ActiveDocument.ActiveView.viewIsometric()
    Gui.ActiveDocument.ActiveView.fitAll()
except:
    pass
print("Success")
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--L", type=float, required=True)
    parser.add_argument("--W", type=float, required=True)
    parser.add_argument("--H", type=float, required=True)
    parser.add_argument("--x", type=float, default=0.0, help="几何中心 X 坐标")
    parser.add_argument("--y", type=float, default=0.0, help="几何中心 Y 坐标")
    parser.add_argument("--z", type=float, default=0.0, help="底面 Z 坐标")
    parser.add_argument("--name", type=str, default="SolidBox")

    args = parser.parse_args()
    cmd = build_box_script(args.L, args.W, args.H, args.x, args.y, args.z, args.name)
    result = send_to_freecad(cmd)

    if "Success" in result or result.strip() == "":
        print(
            f"【生成成功】: {args.name} "
            f"(L={args.L}, W={args.W}, H={args.H}, X={args.x}, Y={args.y}, Z={args.z}) 已定位完成。"
        )
    else:
        print(f"【执行失败】: {result.strip()}")
