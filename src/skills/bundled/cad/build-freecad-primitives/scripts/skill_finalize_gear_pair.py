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
        return f"Error: 连接失败。{str(e)}"


def build_finalize_script(large, pinion, x, y, z, rz):
    return f"""
import FreeCAD as App
import FreeCADGui as Gui

old_doc = App.activeDocument()
if not old_doc:
    print("Error: 找不到活动文档。")
else:
    def find_obj(name):
        obj = old_doc.getObject(name)
        if obj:
            return obj
        for item in old_doc.Objects:
            if item.Label == name:
                return item
        return None

    def global_shape(obj):
        shape = obj.Shape.copy()
        shape.Placement = obj.Placement.multiply(shape.Placement)
        return shape

    large_obj = find_obj("{large}")
    pinion_obj = find_obj("{pinion}") or find_obj("Pinion_Final")

    if not large_obj:
        print("Error: 找不到大齿轮最终件 '{large}'。请先完成 Large_Gear_Final 的倒角生成。")
    else:
        report_lines = []
        report_lines.append("source_doc=" + old_doc.Name)

        for item in old_doc.Objects:
            item_name = item.Name
            item_label = item.Label
            is_large_family = item_name.startswith("Large_Gear_") or item_label.startswith("Large_Gear_")
            is_pinion_family = item_name.startswith("Pinion_") or item_label.startswith("Pinion_")
            if is_large_family:
                item.Visibility = False
            if pinion_obj and is_pinion_family:
                item.Visibility = False

        view_doc_name = "Gear_Final_View"
        if App.getDocument(view_doc_name):
            App.closeDocument(view_doc_name)
        view_doc = App.newDocument(view_doc_name)
        App.setActiveDocument(view_doc_name)
        try:
            Gui.ActiveDocument = Gui.getDocument(view_doc_name)
        except Exception:
            pass

        for stale_name in ["Large_Gear_Display", "Pinion_Display"]:
            stale = view_doc.getObject(stale_name)
            if stale:
                view_doc.removeObject(stale_name)

        large_display_shape = global_shape(large_obj)
        large_display_shape.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), {rz})
        large_display_shape.translate(App.Vector({x}, {y}, {z}))

        large_display = view_doc.addObject("Part::Feature", "Large_Gear_Display")
        large_display.Shape = large_display_shape
        large_display.Label = "Large_Gear_Display"
        large_display.Placement = App.Placement()
        large_display.Visibility = True
        if large_obj.ViewObject and large_display.ViewObject:
            large_display.ViewObject.ShapeColor = large_obj.ViewObject.ShapeColor

        report_lines.append("large_source=" + large_obj.Name)
        report_lines.append("large_display=Large_Gear_Display")

        if pinion_obj:
            pinion_display_shape = global_shape(pinion_obj)
            pinion_display = view_doc.addObject("Part::Feature", "Pinion_Display")
            pinion_display.Shape = pinion_display_shape
            pinion_display.Label = "Pinion_Display"
            pinion_display.Placement = App.Placement()
            pinion_display.Visibility = True
            if pinion_obj.ViewObject and pinion_display.ViewObject:
                pinion_display.ViewObject.ShapeColor = pinion_obj.ViewObject.ShapeColor
            report_lines.append("pinion_source=" + pinion_obj.Name)
            report_lines.append("pinion_display=Pinion_Display")
        else:
            report_lines.append("pinion_source=None")

        view_doc.recompute()
        try:
            Gui.ActiveDocument.ActiveView.viewIsometric()
            Gui.ActiveDocument.ActiveView.fitAll()
        except Exception:
            pass

        for item in view_doc.Objects:
            p = item.Placement.Base
            vis = getattr(item, "Visibility", None)
            report_lines.append(
                f"obj name={{item.Name}} label={{item.Label}} vis={{vis}} base=({{p.x:.3f}},{{p.y:.3f}},{{p.z:.3f}})"
            )

        print("Success")
        for line in report_lines:
            print(line)
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="最终校正齿轮副装配位置并隐藏中间件")
    parser.add_argument("--large", type=str, default="Large_Gear_Final", help="大齿轮最终件名称")
    parser.add_argument("--pinion", type=str, default="Pinion_Final", help="小齿轮最终件名称")
    parser.add_argument("--x", type=float, default=60.0)
    parser.add_argument("--y", type=float, default=0.0)
    parser.add_argument("--z", type=float, default=0.0)
    parser.add_argument("--rz", type=float, default=4.5, help="大齿轮绕 Z 轴旋转角度")

    args = parser.parse_args()
    res = send_to_freecad(build_finalize_script(args.large, args.pinion, args.x, args.y, args.z, args.rz))
    if "Success" in res or res.strip() == "":
        print(f"【装配校正成功】: 大齿轮已定位到 ({args.x}, {args.y}, {args.z})，rz={args.rz}。{res.strip()}")
    else:
        print(f"【装配校正失败】: {res.strip()}")
