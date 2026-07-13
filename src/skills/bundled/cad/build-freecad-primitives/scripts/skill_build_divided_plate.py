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
        return f"Error: {str(e)}"

def build_grid_plate_script(L, W, H, rows, cols, wall, r_out, r_in, name):
    return f"""
import FreeCAD as App
import Part

doc = App.activeDocument() or App.newDocument("Generic_Plate_WS")
if doc.getObject("{name}"): doc.removeObject("{name}")

# 1. 计算单个格子的尺寸
cw = ({L} - ({cols} + 1) * {wall}) / {cols}
ch = ({W} - ({rows} + 1) * {wall}) / {rows}

def make_filleted_box(l, w, h, r, x, y, z, filter_top=True):
    b = Part.makeBox(l, w, h)
    b.translate(App.Vector(x, y, z))
    edges = []
    z_max = z + h
    for e in b.Edges:
        mid_z = e.valueAt((e.FirstParameter + e.LastParameter)/2).z
        if not filter_top or mid_z < z_max - 0.1:
            edges.append(e)
    # 自动安全半径：防止圆角大于几何尺寸
    safe_r = min(r, l/2-0.1, w/2-0.1, h-0.1)
    return b.makeFillet(safe_r, edges) if safe_r > 0.5 else b

try:
    # 生成底座
    base = make_filleted_box({L}, {W}, {H}, {r_out}, -{L}/2, -{W}/2, 0, filter_top=False)

    # 嵌套循环生成切削阵列
    cutters = []
    start_x = -{L}/2 + {wall}
    start_y = -{W}/2 + {wall}

    for i in range({cols}):
        for j in range({rows}):
            tx = start_x + i * (cw + {wall})
            ty = start_y + j * (ch + {wall})
            cutters.append(make_filleted_box(cw, ch, {H}, {r_in}, tx, ty, {wall}))

    # 执行布尔切除
    res_shape = base
    for c in cutters:
        res_shape = res_shape.cut(c)

    obj = doc.addObject("Part::Feature", "{name}")
    obj.Shape = res_shape
    obj.ViewObject.ShapeColor = (0.9, 0.9, 0.8)
    App.ActiveDocument.recompute()
    print("Success")
except Exception as e:
    print("Error: " + str(e))
"""

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--L", type=float, default=250)
    parser.add_argument("--W", type=float, default=200)
    parser.add_argument("--H", type=float, default=20)
    parser.add_argument("--rows", type=int, default=2)
    parser.add_argument("--cols", type=int, default=2)
    parser.add_argument("--wall", type=float, default=8)
    parser.add_argument("--R_out", type=float, default=30)
    parser.add_argument("--R_in", type=float, default=12)
    parser.add_argument("--name", type=str, default="Grid_Plate")
    args = parser.parse_args()
    if args.rows <= 0 or args.cols <= 0:
        print("【执行失败】: rows 和 cols 必须大于 0。")
    elif args.L <= 0 or args.W <= 0 or args.H <= 0 or args.wall <= 0:
        print("【执行失败】: L/W/H/wall 必须为正数。")
    else:
        result = send_to_freecad(build_grid_plate_script(
            args.L, args.W, args.H, args.rows, args.cols, args.wall, args.R_out, args.R_in, args.name
        ))
        if "Success" in result or result.strip() == "":
            print(f"【生成成功】: 分仓板 '{args.name}' 已创建 ({args.rows}x{args.cols})。")
        else:
            print(f"【执行失败】: {result.strip()}")
