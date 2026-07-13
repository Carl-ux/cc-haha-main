import socket
import argparse
import json

def send_to_freecad(code):
    try:
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client.connect(('127.0.0.1', 10430))
        client.send(code.encode('utf-8'))
        response = client.recv(4096).decode('utf-8')
        client.close()
        return response
    except Exception as e:
        return f"Error: 无法连接至 FreeCAD。{str(e)}"

def build_spline_script(pts_json, length, thickness, z, name):
    pts_json_safe = pts_json.replace("'", '"')

    return f"""
import FreeCAD as App
import FreeCADGui as Gui  # 【修复1】：导入 GUI 模块
import Part
import json

doc = App.activeDocument()
if not doc:
    doc = App.newDocument("Master_Agent_Workspace")
if doc.getObject("{name}"):
    doc.removeObject("{name}")

try:
    pts = json.loads('{pts_json_safe}')
    vecs = [App.Vector(p[0], p[1], 0) for p in pts]

    spline = Part.BSplineCurve()
    spline.interpolate(vecs)
    edge = Part.Edge(spline)
    wire = Part.Wire([edge])

    shape_to_make = None
    if {thickness} > 0:
        offset_shape = wire.makeOffset2D({thickness}/2.0, join=1)

        valid_wire = None
        if isinstance(offset_shape, list) and len(offset_shape) > 0:
            valid_wire = offset_shape[0]
        elif hasattr(offset_shape, 'ShapeType'):
            valid_wire = offset_shape

        if valid_wire:
            face = Part.Face(valid_wire)
            shape_to_make = face.extrude(App.Vector(0, 0, {length}))
    else:
        shape_to_make = wire.extrude(App.Vector(0, 0, {length}))

    if shape_to_make:
        shape_to_make.translate(App.Vector(0, 0, {z}))
        obj = doc.addObject("Part::Feature", "{name}")
        obj.Shape = shape_to_make
        if obj.ViewObject:
            obj.ViewObject.ShapeColor = (0.2, 0.6, 0.8)
        doc.recompute()

        # 【修复2】：正确调用 GUI 模块来居中视角，并加上 try 保护以防无头模式报错
        try:
            Gui.ActiveDocument.ActiveView.fitAll()
        except:
            pass

        print("Success")
    else:
        print("Error: 拓扑拉伸或偏移失败，未能生成有效实体。")
except Exception as e:
    print("Error: 样条曲线实体生成失败 - " + str(e))
"""

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="原子动作：基于控制点矩阵生成并拉伸 B 样条曲面")
    parser.add_argument("--points", type=str, required=True, help="二维控制点列表")
    parser.add_argument("--length", type=float, required=True, help="Z轴拉伸长度")
    parser.add_argument("--thickness", type=float, default=2.0, help="曲面厚度")
    parser.add_argument("--z", type=float, default=0.0, help="Z轴装配高度")
    parser.add_argument("--name", type=str, default="BSpline_Part", help="零件名")

    args = parser.parse_args()
    res = send_to_freecad(build_spline_script(args.points, args.length, args.thickness, args.z, args.name))

    if "Success" in res or res.strip() == "":
        print(f"【执行成功】: '{args.name}' B 样条曲面拉伸完毕。")
    else:
        print(f"【执行失败】: {res.strip()}")
