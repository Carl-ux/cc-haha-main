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
        return f"Error: 无法连接至 FreeCAD 宏服务器。错误信息: {str(e)}"

def build_sphere_script(r, name):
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

shape = Part.makeSphere({r})
obj = doc.addObject("Part::Feature", "{name}")
obj.Shape = shape
obj.Label = "{name}"

if obj.ViewObject:
    obj.ViewObject.ShapeColor = (0.9, 0.9, 0.9)

doc.recompute()
Gui.ActiveDocument.ActiveView.viewIsometric()
Gui.ActiveDocument.ActiveView.fitAll()
"""

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="原子动作：生成标准球体")
    parser.add_argument("--r", type=float, required=True, help="球体半径 (mm)")
    parser.add_argument("--name", type=str, default="Sphere", help="零件命名")

    args = parser.parse_args()
    freecad_command = build_sphere_script(args.r, args.name)
    result = send_to_freecad(freecad_command)

    if "Success" in result or result == "":
        print(f"【执行成功】: 已在 FreeCAD 中创建球体 '{args.name}'，半径:{args.r}mm。")
    else:
        print(f"【执行失败】: {result}")
