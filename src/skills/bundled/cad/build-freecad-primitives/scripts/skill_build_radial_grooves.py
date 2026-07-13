import argparse
import socket


def send_to_freecad(code):
    try:
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client.connect(("127.0.0.1", 10430))
        client.send(code.encode("utf-8"))
        return client.recv(4096).decode("utf-8")
    except Exception as e:
        return f"Error: 无法连接至 FreeCAD。{str(e)}"


def build_radial_grooves_script(span, width, depth, x, y, z, name):
    return f"""
import FreeCAD as App
import Part

doc = App.activeDocument()
if not doc:
    doc = App.newDocument("Master_Agent_Workspace")

old_obj = doc.getObject("{name}")
if old_obj:
    doc.removeObject("{name}")

grooves = []
# 生成 0°, 45°, 90°, 135° 四个长方体，交叉形成 8 条放射状凹槽
for angle in [0, 45, 90, 135]:
    box = Part.makeBox({span}, {width}, {depth})
    box.translate(App.Vector(-{span}/2.0, -{width}/2.0, 0))
    box.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), angle)
    grooves.append(box)

comp = Part.makeCompound(grooves)
comp.translate(App.Vector({x}, {y}, {z}))

obj = doc.addObject("Part::Feature", "{name}")
obj.Shape = comp
obj.Label = "{name}"

doc.recompute()
print("Success")
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--span", type=float, default=300.0, help="槽的跨度长度")
    parser.add_argument("--width", type=float, default=2.0, help="槽的宽度")
    parser.add_argument("--depth", type=float, default=1.0, help="槽的深度(切削厚度)")
    parser.add_argument("--x", type=float, default=0.0, help="刀具中心 X 坐标")
    parser.add_argument("--y", type=float, default=0.0, help="刀具中心 Y 坐标")
    parser.add_argument("--z", type=float, required=True, help="刀具底面 Z 坐标")
    parser.add_argument("--name", type=str, default="RadialGrooves")

    args = parser.parse_args()
    if args.span <= 0 or args.width <= 0 or args.depth <= 0:
        print("【执行失败】: span、width、depth 必须为正数。")
    else:
        cmd = build_radial_grooves_script(
            args.span, args.width, args.depth, args.x, args.y, args.z, args.name
        )
        result = send_to_freecad(cmd)
        if "Success" in result or result.strip() == "":
            print(
                f"【生成成功】: 放射槽刀具 '{args.name}' 已创建 "
                f"(X={args.x}, Y={args.y}, Z={args.z})。"
            )
        else:
            print(f"【执行失败】: {result.strip()}")
