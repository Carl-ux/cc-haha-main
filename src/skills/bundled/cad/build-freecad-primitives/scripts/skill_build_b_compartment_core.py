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


def build_b_compartment_core_script(
    L,
    W,
    H,
    rim,
    divider,
    draft,
    main_ratio,
    r_inner,
    clearance,
    x,
    y,
    z,
    name,
):
    return f"""
import math
import FreeCAD as App
import Part
import FreeCADGui as Gui

doc = App.activeDocument()
if not doc:
    doc = App.newDocument("Master_Agent_Workspace")

old_obj = doc.getObject("{name}")
if old_obj:
    doc.removeObject("{name}")


def clamp_radius(radius, length, width):
    return max(0.1, min(radius, length / 2.0 - 0.1, width / 2.0 - 0.1))


def rounded_rect_wire(length, width, radius, z_level):
    radius = clamp_radius(radius, length, width)
    x0 = -length / 2.0
    x1 = length / 2.0
    y0 = -width / 2.0
    y1 = width / 2.0
    k = radius / math.sqrt(2.0)
    edges = [
        Part.makeLine(App.Vector(x0 + radius, y0, z_level), App.Vector(x1 - radius, y0, z_level)),
        Part.Arc(App.Vector(x1 - radius, y0, z_level), App.Vector(x1 - radius + k, y0 + radius - k, z_level), App.Vector(x1, y0 + radius, z_level)).toShape(),
        Part.makeLine(App.Vector(x1, y0 + radius, z_level), App.Vector(x1, y1 - radius, z_level)),
        Part.Arc(App.Vector(x1, y1 - radius, z_level), App.Vector(x1 - radius + k, y1 - radius + k, z_level), App.Vector(x1 - radius, y1, z_level)).toShape(),
        Part.makeLine(App.Vector(x1 - radius, y1, z_level), App.Vector(x0 + radius, y1, z_level)),
        Part.Arc(App.Vector(x0 + radius, y1, z_level), App.Vector(x0 + radius - k, y1 - radius + k, z_level), App.Vector(x0, y1 - radius, z_level)).toShape(),
        Part.makeLine(App.Vector(x0, y1 - radius, z_level), App.Vector(x0, y0 + radius, z_level)),
        Part.Arc(App.Vector(x0, y0 + radius, z_level), App.Vector(x0 + radius - k, y0 + radius - k, z_level), App.Vector(x0 + radius, y0, z_level)).toShape(),
    ]
    return Part.Wire(edges)


def make_core_lobe(length, width, height, radius, center_x, center_y):
    draft_offset = height * math.tan(math.radians({draft}))
    bottom_length = max(length - 2.0 * {clearance}, length * 0.5)
    bottom_width = max(width - 2.0 * {clearance}, width * 0.5)
    top_length = max(bottom_length - 2.0 * draft_offset, bottom_length * 0.55)
    top_width = max(bottom_width - 2.0 * draft_offset, bottom_width * 0.55)
    bottom = rounded_rect_wire(bottom_length, bottom_width, radius, 0)
    top = rounded_rect_wire(top_length, top_width, clamp_radius(radius - draft_offset * 0.5, top_length, top_width), height)
    shape = Part.makeLoft([bottom, top], True, False, False)
    shape.translate(App.Vector(center_x, center_y, 0))
    return shape


try:
    L = {L}
    W = {W}
    H = {H}
    rim = {rim}
    divider = {divider}
    main_ratio = {main_ratio}

    inner_L = L - 2.0 * rim
    inner_W = W - 2.0 * rim
    main_L = inner_L * main_ratio - divider / 2.0
    side_L = inner_L - main_L - divider
    cell_W = (inner_W - 2.0 * divider) / 3.0
    if main_L <= 0 or side_L <= 0 or cell_W <= 0:
        raise ValueError("B型型芯 1+3 分格尺寸无效。")

    x_left = -inner_L / 2.0 + main_L / 2.0
    x_side = inner_L / 2.0 - side_L / 2.0
    side_y_values = [
        inner_W / 2.0 - cell_W / 2.0,
        0,
        -inner_W / 2.0 + cell_W / 2.0,
    ]

    lobes = [make_core_lobe(main_L, inner_W, H, {r_inner}, x_left, 0)]
    for cy in side_y_values:
        lobes.append(make_core_lobe(side_L, cell_W, H, {r_inner}, x_side, cy))

    mounting = Part.makeBox(L, W, max(6.0, H * 0.16))
    mounting.translate(App.Vector(-L / 2.0, -W / 2.0, H))

    shape = Part.makeCompound(lobes + [mounting])
    shape.translate(App.Vector({x}, {y}, {z}))

    obj = doc.addObject("Part::Feature", "{name}")
    obj.Shape = shape
    obj.Label = "{name}"
    if obj.ViewObject:
        obj.ViewObject.ShapeColor = (0.62, 0.66, 0.66)

    doc.recompute()
    try:
        Gui.ActiveDocument.ActiveView.viewIsometric()
        Gui.ActiveDocument.ActiveView.fitAll()
    except:
        pass
    print("Success")
except Exception as e:
    print("Error: B型上模型芯生成失败 - " + str(e))
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="生成 B 系列 1+3 多格上模型芯")
    parser.add_argument("--L", type=float, default=245.0)
    parser.add_argument("--W", type=float, default=180.0)
    parser.add_argument("--H", type=float, default=42.0)
    parser.add_argument("--rim", type=float, default=10.0)
    parser.add_argument("--divider", type=float, default=1.8)
    parser.add_argument("--draft", type=float, default=7.0)
    parser.add_argument("--main_ratio", type=float, default=0.58)
    parser.add_argument("--R_in", type=float, default=7.0)
    parser.add_argument("--clearance", type=float, default=1.2)
    parser.add_argument("--x", type=float, default=0.0)
    parser.add_argument("--y", type=float, default=0.0)
    parser.add_argument("--z", type=float, default=0.0)
    parser.add_argument("--name", type=str, default="B4G_Top_Core")
    args = parser.parse_args()

    if args.L <= 0 or args.W <= 0 or args.H <= 0:
        print("【执行失败】: L/W/H 必须为正数。")
    elif args.clearance < 0:
        print("【执行失败】: clearance 不能为负数。")
    else:
        command = build_b_compartment_core_script(
            args.L,
            args.W,
            args.H,
            args.rim,
            args.divider,
            args.draft,
            args.main_ratio,
            args.R_in,
            args.clearance,
            args.x,
            args.y,
            args.z,
            args.name,
        )
        result = send_to_freecad(command)
        if "Success" in result or result.strip() == "":
            print(f"【生成成功】: B型 1+3 上模型芯 '{args.name}' 已创建。")
        else:
            print(f"【执行失败】: {result.strip()}")
