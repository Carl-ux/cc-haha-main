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
        return f"Error: 无法连接至 FreeCAD 宏服务器。错误信息: {str(e)}"

def build_boolean_cut_script(base_name, tool_name, final_name):
    # FreeCAD 内部执行的宏脚本
    return f"""
import FreeCAD as App
import Part
import FreeCADGui as Gui

doc = App.activeDocument()
if not doc:
    print("Error: 找不到活动文档。")
else:
    def global_shape(obj):
        shape = obj.Shape.copy()
        shape.Placement = obj.Placement.multiply(shape.Placement)
        return shape

    base_obj = doc.getObject("{base_name}")
    tool_obj = doc.getObject("{tool_name}")

    if not base_obj:
        print("Error: 找不到基体零件 '{base_name}'。")
    elif not tool_obj:
        print("Error: 找不到刀具零件 '{tool_name}'。")
    else:
        # 清理可能存在的同名旧成品
        old_final = doc.getObject("{final_name}")
        if old_final:
            doc.removeObject("{final_name}")

        # 1. 执行核心原子操作：布尔切除 (Cut)
        final_shape = global_shape(base_obj).cut(global_shape(tool_obj))

        # 2. 生成最终实体
        final_obj = doc.addObject("Part::Feature", "{final_name}")
        final_obj.Shape = final_shape
        final_obj.Label = "{final_name}"
        final_obj.Placement = App.Placement()

        # 3. 隐藏用于加工的原始基体和刀具
        base_obj.Visibility = False
        tool_obj.Visibility = False

        # 4. 给最终成品上一个工业质感的颜色 (钢蓝色)
        if final_obj.ViewObject:
            final_obj.ViewObject.ShapeColor = (0.4, 0.5, 0.6)

        doc.recompute()
        Gui.ActiveDocument.ActiveView.viewIsometric()
        Gui.ActiveDocument.ActiveView.fitAll()
        print("Success")
"""

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="原子动作：布尔切除 (Base - Tool)")
    parser.add_argument("--base", type=str, required=True, help="被切削的基体零件名称")
    parser.add_argument("--tool", type=str, required=True, help="用于切削的刀具零件名称")
    parser.add_argument("--name", type=str, default="Final_Machined_Part", help="切除后生成的新零件名称")

    args = parser.parse_args()

    freecad_command = build_boolean_cut_script(args.base, args.tool, args.name)
    result = send_to_freecad(freecad_command)

    if "Success" in result or result.strip() == "":
        print(f"【执行成功】: 已完成布尔切除。基体 '{args.base}' 减去 刀具 '{args.tool}'，生成最终成品 '{args.name}'。")
    else:
        print(f"【执行失败】: {result}")
