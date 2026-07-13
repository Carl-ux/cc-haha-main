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


def build_b_compartment_cavity_script(
    L,
    W,
    H,
    rim,
    divider,
    divider_height,
    step_depth,
    draft,
    main_ratio,
    r_outer,
    r_inner,
    x,
    y,
    z,
    visible,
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
        Part.Arc(
            App.Vector(x1 - radius, y0, z_level),
            App.Vector(x1 - radius + k, y0 + radius - k, z_level),
            App.Vector(x1, y0 + radius, z_level),
        ).toShape(),
        Part.makeLine(App.Vector(x1, y0 + radius, z_level), App.Vector(x1, y1 - radius, z_level)),
        Part.Arc(
            App.Vector(x1, y1 - radius, z_level),
            App.Vector(x1 - radius + k, y1 - radius + k, z_level),
            App.Vector(x1 - radius, y1, z_level),
        ).toShape(),
        Part.makeLine(App.Vector(x1 - radius, y1, z_level), App.Vector(x0 + radius, y1, z_level)),
        Part.Arc(
            App.Vector(x0 + radius, y1, z_level),
            App.Vector(x0 + radius - k, y1 - radius + k, z_level),
            App.Vector(x0, y1 - radius, z_level),
        ).toShape(),
        Part.makeLine(App.Vector(x0, y1 - radius, z_level), App.Vector(x0, y0 + radius, z_level)),
        Part.Arc(
            App.Vector(x0, y0 + radius, z_level),
            App.Vector(x0 + radius - k, y0 + radius - k, z_level),
            App.Vector(x0 + radius, y0, z_level),
        ).toShape(),
    ]
    return Part.Wire(edges)


def make_drafted_pocket(length, width, height, radius, center_x, center_y):
    draft_offset = height * math.tan(math.radians({draft}))
    bottom_length = max(length - 2.0 * draft_offset, length * 0.55)
    bottom_width = max(width - 2.0 * draft_offset, width * 0.55)
    bottom_radius = clamp_radius(radius - draft_offset * 0.5, bottom_length, bottom_width)
    top_radius = clamp_radius(radius, length, width)

    bottom = rounded_rect_wire(bottom_length, bottom_width, bottom_radius, 0)
    top = rounded_rect_wire(length, width, top_radius, height)
    shape = Part.makeLoft([bottom, top], True, False, False)
    shape.translate(App.Vector(center_x, center_y, 0))
    return shape


try:
    L = {L}
    W = {W}
    H = {H}
    rim = {rim}
    divider = {divider}
    divider_height = {divider_height}
    step_depth = {step_depth}
    main_ratio = {main_ratio}

    inner_L = L - 2.0 * rim
    inner_W = W - 2.0 * rim
    if inner_L <= 0 or inner_W <= 0:
        raise ValueError("rim 过大，导致内腔尺寸为负。")

    main_L = inner_L * main_ratio - divider / 2.0
    side_L = inner_L - main_L - divider
    cell_W = (inner_W - 2.0 * divider) / 3.0
    if main_L <= 0 or side_L <= 0 or cell_W <= 0:
        raise ValueError("divider 或 main_ratio 导致 1+3 分格尺寸无效。")

    x_left = -inner_L / 2.0 + main_L / 2.0
    x_side = inner_L / 2.0 - side_L / 2.0
    side_y_values = [
        inner_W / 2.0 - cell_W / 2.0,
        0,
        -inner_W / 2.0 + cell_W / 2.0,
    ]

    pockets = [
        make_drafted_pocket(main_L, inner_W, H, {r_inner}, x_left, 0),
    ]
    for cy in side_y_values:
        pockets.append(make_drafted_pocket(side_L, cell_W, H, {r_inner}, x_side, cy))

    # 将隔板顶面降到 divider_height，并用浅台阶表达 PDF 中的回字形分型面提示。
    relief_height = max(0.1, H - divider_height + 0.5)
    step_width = max(divider * 2.0, 4.0)
    vertical_divider_x = -inner_L / 2.0 + main_L + divider / 2.0

    reliefs = []
    vertical_relief = Part.makeBox(step_width, inner_W, relief_height)
    vertical_relief.translate(App.Vector(vertical_divider_x - step_width / 2.0, -inner_W / 2.0, divider_height))
    reliefs.append(vertical_relief)

    for boundary_y in [cell_W / 2.0 + divider / 2.0, -cell_W / 2.0 - divider / 2.0]:
        horizontal_relief = Part.makeBox(side_L, step_width, relief_height)
        horizontal_relief.translate(App.Vector(x_side - side_L / 2.0, boundary_y - step_width / 2.0, divider_height))
        reliefs.append(horizontal_relief)

    # 外周浅台阶用于表达盒口卡扣/分型区域，而不是直接替代正式顺块机构。
    top_step = Part.makeBox(L, W, step_depth)
    top_step.translate(App.Vector(-L / 2.0, -W / 2.0, H - step_depth))
    inner_step_void = Part.makeBox(L - 2.0 * rim, W - 2.0 * rim, step_depth + 0.2)
    inner_step_void.translate(App.Vector(-(L - 2.0 * rim) / 2.0, -(W - 2.0 * rim) / 2.0, H - step_depth - 0.1))
    perimeter_step = top_step.cut(inner_step_void)

    tool_shape = Part.makeCompound(pockets + reliefs + [perimeter_step])
    tool_shape.translate(App.Vector({x}, {y}, {z}))

    obj = doc.addObject("Part::Feature", "{name}")
    obj.Shape = tool_shape
    obj.Label = "{name}"
    obj.Visibility = {visible}
    if obj.ViewObject:
        obj.ViewObject.ShapeColor = (0.2, 0.55, 0.75)

    doc.recompute()
    try:
        Gui.ActiveDocument.ActiveView.viewIsometric()
        Gui.ActiveDocument.ActiveView.fitAll()
    except:
        pass
    print("Success")
except Exception as e:
    print("Error: B型多格型腔刀具生成失败 - " + str(e))
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="生成 B 系列 1+3 多格快餐盒型腔切削刀具")
    parser.add_argument("--L", type=float, default=245.0, help="产品/型腔外形长度")
    parser.add_argument("--W", type=float, default=180.0, help="产品/型腔外形宽度")
    parser.add_argument("--H", type=float, default=45.0, help="型腔深度")
    parser.add_argument("--rim", type=float, default=10.0, help="外周封边/边框宽度")
    parser.add_argument("--divider", type=float, default=1.8, help="隔板厚度")
    parser.add_argument("--divider_height", type=float, default=40.0, help="隔板有效高度")
    parser.add_argument("--step_depth", type=float, default=0.5, help="回字形分型台阶深度")
    parser.add_argument("--draft", type=float, default=7.0, help="拔模角，单位度")
    parser.add_argument("--main_ratio", type=float, default=0.58, help="左侧主格占内腔长度比例")
    parser.add_argument("--R_out", type=float, default=18.0, help="预留外轮廓圆角参数")
    parser.add_argument("--R_in", type=float, default=8.0, help="分格内圆角半径")
    parser.add_argument("--x", type=float, default=0.0, help="刀具中心 X 坐标")
    parser.add_argument("--y", type=float, default=0.0, help="刀具中心 Y 坐标")
    parser.add_argument("--z", type=float, default=0.0, help="刀具底面 Z 坐标")
    parser.add_argument(
        "--visible",
        type=str,
        default="false",
        choices=["true", "false"],
        help="是否显示切削刀具，默认 false，避免遮挡最终型腔",
    )
    parser.add_argument("--name", type=str, default="B4GCompartmentCavityTool")
    args = parser.parse_args()

    errors = []
    if args.L <= 0 or args.W <= 0 or args.H <= 0:
        errors.append("L/W/H 必须为正数。")
    if args.rim <= 0 or args.divider <= 0:
        errors.append("rim 和 divider 必须为正数。")
    if args.divider_height <= 0 or args.divider_height >= args.H:
        errors.append("divider_height 必须大于 0 且小于 H。")
    if args.step_depth <= 0:
        errors.append("step_depth 必须为正数。")
    if args.draft < 0:
        errors.append("draft 不能为负数。")
    if not 0.35 <= args.main_ratio <= 0.75:
        errors.append("main_ratio 建议位于 0.35 到 0.75 之间。")
    if args.L - 2 * args.rim <= 0 or args.W - 2 * args.rim <= 0:
        errors.append("rim 过大，导致内腔尺寸无效。")

    if errors:
        print("【执行失败】: " + " ".join(errors))
    else:
        command = build_b_compartment_cavity_script(
            args.L,
            args.W,
            args.H,
            args.rim,
            args.divider,
            args.divider_height,
            args.step_depth,
            args.draft,
            args.main_ratio,
            args.R_out,
            args.R_in,
            args.x,
            args.y,
            args.z,
            "True" if args.visible == "true" else "False",
            args.name,
        )
        result = send_to_freecad(command)
        if "Success" in result or result.strip() == "":
            print(
                f"【生成成功】: B型 1+3 多格型腔刀具 '{args.name}' 已创建 "
                f"(L={args.L}, W={args.W}, H={args.H}, divider={args.divider}, draft={args.draft}°)。"
            )
        else:
            print(f"【执行失败】: {result.strip()}")
