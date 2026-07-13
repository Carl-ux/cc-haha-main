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


def build_ring_cutter_script(r_outer, r_inner, h, x, y, z, name):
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

outer_shape = Part.makeCylinder({r_outer}, {h})
inner_shape = Part.makeCylinder({r_inner}, {h} + 2.0)
inner_shape.translate(App.Vector(0, 0, -1.0))
ring_shape = outer_shape.cut(inner_shape)
ring_shape.translate(App.Vector({x}, {y}, {z}))

obj = doc.addObject("Part::Feature", "{name}")
obj.Shape = ring_shape
obj.Label = "{name}"

if obj.ViewObject:
    obj.ViewObject.ShapeColor = (0.9, 0.25, 0.15)
    obj.ViewObject.Transparency = 65

doc.recompute()
try:
    Gui.ActiveDocument.ActiveView.viewIsometric()
    Gui.ActiveDocument.ActiveView.fitAll()
except:
    pass
print("Success")
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="原子动作：生成环形管状切削刀具")
    parser.add_argument("--r_outer", type=float, required=True, help="外半径 (mm)")
    parser.add_argument("--r_inner", type=float, required=True, help="内半径 (mm)")
    parser.add_argument("--h", type=float, required=True, help="高度/切削深度 (mm)")
    parser.add_argument("--x", type=float, default=0.0, help="圆心 X 坐标")
    parser.add_argument("--y", type=float, default=0.0, help="圆心 Y 坐标")
    parser.add_argument("--z", type=float, default=0.0, help="底面 Z 坐标")
    parser.add_argument("--name", type=str, default="RingCutter", help="刀具名称")

    args = parser.parse_args()
    if args.r_outer <= 0 or args.r_inner <= 0 or args.h <= 0:
        print("【执行失败】: r_outer、r_inner、h 必须为正数。")
    elif args.r_outer <= args.r_inner:
        print("【执行失败】: r_outer 必须大于 r_inner。")
    else:
        result = send_to_freecad(
            build_ring_cutter_script(
                args.r_outer,
                args.r_inner,
                args.h,
                args.x,
                args.y,
                args.z,
                args.name,
            )
        )
        if "Success" in result or result.strip() == "":
            print(
                f"【生成成功】: 环形刀具 '{args.name}' 已创建 "
                f"(r_outer={args.r_outer}, r_inner={args.r_inner}, h={args.h}, "
                f"X={args.x}, Y={args.y}, Z={args.z})。"
            )
        else:
            print(f"【执行失败】: {result.strip()}")
