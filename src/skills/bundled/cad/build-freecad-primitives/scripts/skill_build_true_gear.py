import socket
import argparse
import math

def send_to_freecad(code):
    try:
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client.connect(('127.0.0.1', 10430))
        client.send(code.encode('utf-8'))
        response = client.recv(4096).decode('utf-8')
        client.close()
        return response
    except Exception as e:
        return f"Error: 无法连接至 FreeCAD 宏服务器。"

def build_true_gear_script(m, z, thickness, name):
    return f"""
import FreeCAD as App
import Part
import math
import FreeCADGui as Gui

doc = App.activeDocument()
if not doc:
    doc = App.newDocument("Master_Agent_Workspace")

if doc.getObject("{name}"):
    doc.removeObject("{name}")

m = {m}
z = {z}
thickness = {thickness}

# 严格按机械标准生成齿廓边界
df = m * (z - 2.5)  # 齿根圆
da = m * (z + 2.0)  # 齿顶圆

r_root = df / 2.0
r_tip = da / 2.0

# 生成基座
base = Part.makeCylinder(r_root, thickness)

# 生成轮齿并阵列
tooth_h = r_tip - r_root
tooth_w = (math.pi * m) / 2.0
teeth = []

for i in range(z):
    angle = (2 * math.pi / z) * i
    t = Part.makeBox(tooth_h + 0.1, tooth_w, thickness)
    t.translate(App.Vector(r_root - 0.1, -tooth_w/2.0, 0))
    t.rotate(App.Vector(0,0,0), App.Vector(0,0,1), math.degrees(angle))
    teeth.append(t)

# 布尔并集
gear_body = base
for t in teeth:
    gear_body = gear_body.fuse(t)

obj = doc.addObject("Part::Feature", "{name}")
obj.Shape = gear_body
obj.Label = "{name}"

if obj.ViewObject:
    obj.ViewObject.ShapeColor = (0.7, 0.5, 0.2) # 齿轮黄铜色

doc.recompute()
try:
    Gui.ActiveDocument.ActiveView.fitAll()
except:
    pass
print("Success")
"""

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--m", type=float, required=True)
    parser.add_argument("--z", type=int, required=True)
    parser.add_argument("--thickness", type=float, required=True)
    parser.add_argument("--name", type=str, required=True)

    args = parser.parse_args()
    if args.m <= 0 or args.z <= 2 or args.thickness <= 0:
        print("【执行失败】: m、thickness 必须大于 0，z 必须大于 2。")
    else:
        res = send_to_freecad(build_true_gear_script(args.m, args.z, args.thickness, args.name))
        if "Success" in res or res.strip() == "":
            print(f"【生成成功】: 真齿轮 '{args.name}' 已生成 (m={args.m}, z={args.z})。")
        else:
            print(f"【执行失败】: {res.strip()}")
