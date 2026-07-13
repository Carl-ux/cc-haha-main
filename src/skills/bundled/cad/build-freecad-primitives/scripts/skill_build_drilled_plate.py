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

def build_drilled_plate_script(L, W, H, R, margin, name):
    # FreeCAD 内部执行的宏脚本
    return f"""
import FreeCAD as App
import Part
import FreeCADGui as Gui

doc = App.activeDocument()
if not doc:
    doc = App.newDocument("Master_Agent_Workspace")

# 清理重名零件，便于 Agent 迭代重试
old_obj = doc.getObject("{name}")
if old_obj:
    doc.removeObject("{name}")

l = {L}
w = {W}
h = {H}
r = {R}
margin = {margin}

# 1. 生成基础长方体，并将其几何中心平移至绝对坐标原点 (0,0,0)
base_box = Part.makeBox(l, w, h)
base_box.translate(App.Vector(-l/2.0, -w/2.0, 0))

# 2. 计算四个角孔的绝对坐标 (基于原点对称)
# 为了确保布尔切除干净，切削圆柱体高度加长 2mm，并下沉 1mm
cyl_h = h + 2.0
dx = l/2.0 - margin
dy = w/2.0 - margin

hole_centers = [
    (dx, dy),
    (-dx, dy),
    (dx, -dy),
    (-dx, -dy)
]

# 3. 循环生成并切除四个孔
plate_shape = base_box
for cx, cy in hole_centers:
    hole = Part.makeCylinder(r, cyl_h)
    hole.translate(App.Vector(cx, cy, -1.0))
    plate_shape = plate_shape.cut(hole)

# 4. 生成最终实体并赋予工程显示属性
obj = doc.addObject("Part::Feature", "{name}")
obj.Shape = plate_shape
obj.Label = "{name}"

if obj.ViewObject:
    # 赋予接近铝合金或钢材的视觉表现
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
    parser = argparse.ArgumentParser(description="原子动作：生成对称孔位基板")
    parser.add_argument("--L", type=float, required=True, help="板长 (mm)")
    parser.add_argument("--W", type=float, required=True, help="板宽 (mm)")
    parser.add_argument("--H", type=float, required=True, help="板厚 (mm)")
    parser.add_argument("--R", type=float, required=True, help="孔半径 (mm)")
    parser.add_argument("--margin", type=float, required=True, help="孔中心距边缘距离 (mm)")
    parser.add_argument("--name", type=str, default="DrilledPlate", help="零件名称")

    args = parser.parse_args()

    # 简单防呆校验
    if args.margin * 2 >= args.L or args.margin * 2 >= args.W:
        print("【执行失败】: 逻辑错误，边距(margin)过大，导致孔位重叠或超出板边界！")
    elif args.R >= args.margin:
        print("【执行失败】: 逻辑错误，孔半径(R)大于或等于边距(margin)，孔将破出边缘！")
    else:
        freecad_command = build_drilled_plate_script(args.L, args.W, args.H, args.R, args.margin, args.name)
        result = send_to_freecad(freecad_command)

        if "Success" in result or result.strip() == "":
            print(f"【生成成功】: 已创建孔板 '{args.name}' (L={args.L}, W={args.W}, margin={args.margin}, 绝对坐标系中心对齐)。")
        else:
            print(f"【执行失败】: {result}")
