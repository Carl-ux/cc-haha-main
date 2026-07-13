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
        return f"Error: 连接失败。{str(e)}"

def build_spring_script(R_mean, r_wire, pitch, turns, name):
    return f"""
import FreeCAD as App
import Part
import FreeCADGui as Gui

doc = App.activeDocument()
if not doc:
    doc = App.newDocument("Master_Agent_Workspace")

if doc.getObject("{name}"):
    doc.removeObject("{name}")

R = {R_mean}
r = {r_wire}
p = {pitch}
n = {turns}
h = p * n

try:
    # 1. 生成螺旋线轨迹 (作为路径)
    helix = Part.makeHelix(p, h, R)
    wire_path = Part.Wire([helix])

    # 2. 生成截面圆的线框 (注意：只需要 Wire，不需要转成 Face)
    # 将圆心放置在螺旋线起点 (R, 0, 0)，法向 (0, 1, 0) 与螺旋线起始切向一致
    circle = Part.makeCircle(r, App.Vector(R, 0, 0), App.Vector(0, 1, 0))
    profile_wire = Part.Wire([circle])

    # 3. 使用 makePipeShell 沿轨迹扫掠生成实体
    # 参数: [截面列表], makeSolid=True, isFrenet=True (保持截面法向跟随轨迹弯曲)
    spring_shape = wire_path.makePipeShell([profile_wire], True, True)

    obj = doc.addObject("Part::Feature", "{name}")
    obj.Shape = spring_shape
    obj.Label = "{name}"

    if obj.ViewObject:
        obj.ViewObject.ShapeColor = (0.6, 0.6, 0.65)

    doc.recompute()
    Gui.ActiveDocument.ActiveView.fitAll()
    print("Success")
except Exception as e:
    # 捕获异常反馈给 Agent 的小脑
    print("Error: FreeCAD sweep failed - " + str(e))
"""

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="原子动作：生成螺旋弹簧")
    parser.add_argument("--R", type=float, required=True, help="螺旋中心线半径 (mm)")
    parser.add_argument("--r", type=float, required=True, help="簧丝半径 (mm)")
    parser.add_argument("--pitch", type=float, required=True, help="节距 (mm)")
    parser.add_argument("--turns", type=float, required=True, help="有效圈数")
    parser.add_argument("--name", type=str, default="Spring", help="零件名")

    args = parser.parse_args()
    freecad_command = build_spring_script(args.R, args.r, args.pitch, args.turns, args.name)
    result = send_to_freecad(freecad_command)

    if "Success" in result or result.strip() == "":
        print(f"【生成成功】: 弹簧 '{args.name}' 已创建 (中径={args.R}, 高度={args.pitch * args.turns})。")
    else:
        print(f"【执行失败】: {result.strip()}")
