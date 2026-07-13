import socket
import argparse
import sys

def send_to_freecad(code):
    try:
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client.connect(('127.0.0.1', 10430)) # 确保端口与宏服务器一致
        client.send(code.encode('utf-8'))
        response = client.recv(4096).decode('utf-8')
        client.close()
        return response
    except Exception as e:
        return f"Error: 无法连接至 FreeCAD 宏服务器。错误信息: {str(e)}"

def build_hex_nut_script(r_out, r_in, h, x, y, z, name):
    # 将所需的数学库和逻辑直接写进传给 FreeCAD 的字符串中
    return f"""
import FreeCAD as App
import Part
import FreeCADGui as Gui
import math

doc = App.activeDocument()
if not doc:
    doc = App.newDocument("Master_Agent_Workspace")

old_obj = doc.getObject("{name}")
if old_obj:
    doc.removeObject("{name}")

try:
    # 1. 计算正六边形的 6 个顶点 (使用外接圆半径 r_out)
    vertices = []
    for i in range(7): # 循环 7 次是为了首尾闭合
        angle_deg = 60 * i
        angle_rad = math.radians(angle_deg)
        vx = {r_out} * math.cos(angle_rad)
        vy = {r_out} * math.sin(angle_rad)
        vertices.append(App.Vector(vx, vy, 0))

    # 2. 生成正六边形线框并转为面
    hex_wire = Part.makePolygon(vertices)
    hex_face = Part.Face(hex_wire)

    # 3. 沿 Z 轴拉伸成六角棱柱
    hex_prism = hex_face.extrude(App.Vector(0, 0, {h}))

    # 4. 生成中心通孔圆柱
    inner_hole = Part.makeCylinder({r_in}, {h})

    # 5. 布尔切除，得到螺母实体
    nut_shape = hex_prism.cut(inner_hole)

    # 6. 平移装配到指定的 (X, Y, Z) 坐标
    nut_shape.translate(App.Vector({x}, {y}, {z}))

    # 7. 放入文档显示
    obj = doc.addObject("Part::Feature", "{name}")
    obj.Shape = nut_shape
    obj.Label = "{name}"

    doc.recompute()
    try:
        Gui.ActiveDocument.ActiveView.viewIsometric()
        Gui.ActiveDocument.ActiveView.fitAll()
    except:
        pass
    print("Success")
except Exception as e:
    print(f"Error: {{str(e)}}")
"""

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="复合动作：生成六角锁紧螺母")
    parser.add_argument("--R_out", type=float, required=True, help="六角螺母外接圆半径 (mm)")
    parser.add_argument("--R_in", type=float, required=True, help="中心通孔半径 (mm)")
    parser.add_argument("--H", type=float, required=True, help="螺母厚度/高度 (mm)")
    parser.add_argument("--x", type=float, default=0.0, help="底面中心 X 坐标 (mm)")
    parser.add_argument("--y", type=float, default=0.0, help="底面中心 Y 坐标 (mm)")
    parser.add_argument("--z", type=float, default=0.0, help="底面中心 Z 坐标 (mm)")
    parser.add_argument("--name", type=str, default="Hex_Nut", help="零件在树结构中的名称")

    args = parser.parse_args()

    # 执行
    freecad_command = build_hex_nut_script(args.R_out, args.R_in, args.H, args.x, args.y, args.z, args.name)
    result = send_to_freecad(freecad_command)

    if "Error" not in result:
        print(f"【执行成功】: 已创建六角螺母 '{args.name}' (外廓R:{args.R_out}, 内孔R:{args.R_in}, 厚:{args.H})，装配于({args.x}, {args.y}, {args.z})。")
    else:
        print(f"【执行失败】: {result}")