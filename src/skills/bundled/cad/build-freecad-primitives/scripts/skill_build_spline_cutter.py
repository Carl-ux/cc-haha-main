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
        return f"Error: 无法连接至 FreeCAD 宏服务器。错误信息: {str(e)}"

def build_spline_cutter_script(N, D, d, h, name):
    # FreeCAD 内部执行的宏脚本
    return f"""
import FreeCAD as App
import Part
import math
import FreeCADGui as Gui

doc = App.activeDocument()
if not doc:
    doc = App.newDocument("Master_Agent_Workspace")

old_obj = doc.getObject("{name}")
if old_obj:
    doc.removeObject("{name}")

# --- 几何参数 ---
sn = {N}          # 花键齿数
sD = {D}          # 大径
sd = {d}          # 小径
base_h = {h}      # 基体高度
# 刀具高度加长 2mm，确保能彻底贯穿基体 (CAD 切除的常规做法)
cutter_h = base_h + 2.0

# 计算花键单个键齿的理论宽度 W = (小径 * pi) / (2 * 齿数)
sw = (math.pi * sd) / (2.0 * sn)

# 1. 中心光孔切削体
center_hole = Part.makeCylinder(sd / 2.0, cutter_h)
center_hole.translate(App.Vector(0, 0, -1.0)) # 下沉1mm确保切透底面

# 2. 阵列生成外围的键齿切削槽
spline_slots = []
for i in range(sn):
    ang = (2 * math.pi / sn) * i

    # 键槽长度 = (大径 - 小径)/2 + 1mm冗余量
    slot_len = (sD - sd) / 2.0 + 1.0
    slot = Part.makeBox(slot_len, sw, cutter_h)

    # 将长方体移动到小径边缘，并居中对其
    slot.translate(App.Vector(sd / 2.0 - 0.5, -sw / 2.0, -1.0))
    # 绕 Z 轴旋转阵列
    slot.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), math.degrees(ang))
    spline_slots.append(slot)

# 3. 将中心孔和所有键齿融合为一个整体刀具
cutter_shape = center_hole
for slot in spline_slots:
    cutter_shape = cutter_shape.fuse(slot)

# 4. 生成实体并上色
obj = doc.addObject("Part::Feature", "{name}")
obj.Shape = cutter_shape
obj.Label = "{name}"

if obj.ViewObject:
    # 设为半透明的红色，代表这是用于切削的“负向刀具”
    obj.ViewObject.ShapeColor = (0.8, 0.2, 0.2)
    obj.ViewObject.Transparency = 50

doc.recompute()
try:
    Gui.ActiveDocument.ActiveView.viewIsometric()
    Gui.ActiveDocument.ActiveView.fitAll()
except:
    pass
print("Success")
"""

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="原子动作：生成花键切削刀具")
    parser.add_argument("--N", type=int, required=True, help="花键齿数")
    parser.add_argument("--D", type=float, required=True, help="大径 (mm)")
    parser.add_argument("--d", type=float, required=True, help="小径 (mm)")
    parser.add_argument("--h", type=float, required=True, help="被切削基体的高度 (mm)")
    parser.add_argument("--name", type=str, default="SplineCutter", help="刀具名")

    args = parser.parse_args()

    if args.D <= args.d:
        print("【执行失败】: 逻辑错误，大径 (D) 必须大于小径 (d)！")
    else:
        freecad_command = build_spline_cutter_script(args.N, args.D, args.d, args.h, args.name)
        result = send_to_freecad(freecad_command)

        if "Success" in result or result.strip() == "":
            print(f"【执行成功】: 已创建花键切削体 '{args.name}' (N={args.N}, 大径={args.D}, 小径={args.d})。")
        else:
            print(f"【执行失败】: {result}")
