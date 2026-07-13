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


def build_b_exhaust_grooves_script(L, W, groove_len, width, depth, x, y, z, name):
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
long_y = [{W}/2.0 - {width}/2.0, -{W}/2.0 - {width}/2.0]
long_xs = [-{L} * 0.36, -{L} * 0.12, {L} * 0.12, {L} * 0.36]
for gy in long_y:
    for gx in long_xs:
        box = Part.makeBox({groove_len}, {width}, {depth})
        box.translate(App.Vector(gx - {groove_len}/2.0, gy, 0))
        grooves.append(box)

short_x = [{L}/2.0 - {width}/2.0, -{L}/2.0 - {width}/2.0]
short_ys = [-{W} * 0.22, {W} * 0.22]
for gx in short_x:
    for gy in short_ys:
        box = Part.makeBox({width}, {groove_len}, {depth})
        box.translate(App.Vector(gx, gy - {groove_len}/2.0, 0))
        grooves.append(box)

shape = Part.makeCompound(grooves)
shape.translate(App.Vector({x}, {y}, {z}))

obj = doc.addObject("Part::Feature", "{name}")
obj.Shape = shape
obj.Label = "{name}"
if obj.ViewObject:
    obj.ViewObject.ShapeColor = (0.15, 0.25, 0.35)
doc.recompute()
print("Success")
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="生成 B 系列矩形周向排气槽切削刀具")
    parser.add_argument("--L", type=float, default=245.0)
    parser.add_argument("--W", type=float, default=180.0)
    parser.add_argument("--groove_len", type=float, default=34.0)
    parser.add_argument("--width", type=float, default=4.0)
    parser.add_argument("--depth", type=float, default=1.0)
    parser.add_argument("--x", type=float, default=0.0)
    parser.add_argument("--y", type=float, default=0.0)
    parser.add_argument("--z", type=float, required=True)
    parser.add_argument("--name", type=str, default="B4G_Exhaust_Grooves")
    args = parser.parse_args()

    if args.L <= 0 or args.W <= 0 or args.groove_len <= 0 or args.width <= 0 or args.depth <= 0:
        print("【执行失败】: L/W/groove_len/width/depth 必须为正数。")
    else:
        command = build_b_exhaust_grooves_script(
            args.L,
            args.W,
            args.groove_len,
            args.width,
            args.depth,
            args.x,
            args.y,
            args.z,
            args.name,
        )
        result = send_to_freecad(command)
        if "Success" in result or result.strip() == "":
            print(f"【生成成功】: B型矩形周向排气槽刀具 '{args.name}' 已创建。")
        else:
            print(f"【执行失败】: {result.strip()}")
