from __future__ import annotations

import argparse
import socket


def send_to_freecad(code: str) -> str:
    try:
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client.connect(("127.0.0.1", 10430))
        client.send(code.encode("utf-8"))
        response = client.recv(4096).decode("utf-8")
        client.close()
        return response
    except Exception as exc:
        return f"Error: 无法连接至 FreeCAD 宏服务器。错误信息: {str(exc)}"


def _py_string(value: str) -> str:
    return repr(value)


def build_script(L: float, W: float, H: float, x: float, y: float, z: float, rz: float, color: str, name: str) -> str:
    return f"""
import FreeCAD as App
import Part
import FreeCADGui as Gui

doc = App.activeDocument()
if not doc:
    doc = App.newDocument("Master_Agent_Workspace")

name = {_py_string(name)}
old_obj = doc.getObject(name)
if old_obj:
    doc.removeObject(name)

L = {L}
W = {W}
H = {H}
x = {x}
y = {y}
z = {z}
rz = {rz}

shape = Part.makeBox(L, W, H)
shape.translate(App.Vector(x - L / 2.0, y - W / 2.0, z))
shape.rotate(App.Vector(x, y, z + H / 2.0), App.Vector(0, 0, 1), rz)

obj = doc.addObject("Part::Feature", name)
obj.Shape = shape
obj.Label = name

color_map = {{
    "steel": (0.62, 0.68, 0.70),
    "light_steel": (0.76, 0.84, 0.84),
    "dark_steel": (0.32, 0.36, 0.38),
    "yellow": (1.0, 0.66, 0.0),
    "orange": (0.95, 0.45, 0.0),
    "black": (0.05, 0.05, 0.05),
    "blue": (0.10, 0.45, 0.85),
    "red": (0.90, 0.06, 0.04),
}}
if obj.ViewObject:
    obj.ViewObject.ShapeColor = color_map.get({_py_string(color)}, (0.72, 0.72, 0.72))

doc.recompute()
try:
    Gui.ActiveDocument.ActiveView.viewIsometric()
    Gui.ActiveDocument.ActiveView.fitAll()
except Exception:
    pass
print("Success")
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="L1 primitive: build a centered box rotated around Z")
    parser.add_argument("--L", type=float, required=True)
    parser.add_argument("--W", type=float, required=True)
    parser.add_argument("--H", type=float, required=True)
    parser.add_argument("--x", type=float, default=0.0)
    parser.add_argument("--y", type=float, default=0.0)
    parser.add_argument("--z", type=float, default=0.0)
    parser.add_argument("--rz", type=float, default=0.0)
    parser.add_argument("--color", type=str, default="steel")
    parser.add_argument("--name", type=str, required=True)
    args = parser.parse_args()

    if args.L <= 0 or args.W <= 0 or args.H <= 0:
        print("【执行失败】: L/W/H must be > 0.")
        return

    result = send_to_freecad(build_script(args.L, args.W, args.H, args.x, args.y, args.z, args.rz, args.color, args.name))
    if "Success" in result or result.strip() == "":
        print(f"【生成成功】: 已创建定向长方体 '{args.name}'。")
    else:
        print(f"【执行失败】: {result.strip()}")


if __name__ == "__main__":
    main()
