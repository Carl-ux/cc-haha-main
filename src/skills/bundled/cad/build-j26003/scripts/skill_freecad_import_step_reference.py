import argparse
import os
import socket


def send_to_freecad(code):
    try:
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client.connect(("127.0.0.1", 10430))
        client.send(code.encode("utf-8"))
        response = client.recv(65536).decode("utf-8", errors="replace")
        client.close()
        return response
    except Exception as exc:
        return f"Error: 无法连接至 FreeCAD 宏服务器。错误信息: {exc}"


def build_import_script(step_path, name, visibility):
    return f"""
import os
import FreeCAD as App
import Part

STEP_PATH = {step_path!r}
OBJECT_NAME = {name!r}
VISIBILITY = {bool(visibility)!r}

doc = App.activeDocument()
if not doc:
    doc = App.newDocument("J26003_FreeCAD_Replay")

if not os.path.exists(STEP_PATH):
    print("Error: STEP file not found: " + STEP_PATH)
else:
    old_obj = doc.getObject(OBJECT_NAME)
    if old_obj:
        doc.removeObject(OBJECT_NAME)

    shape = Part.Shape()
    shape.read(STEP_PATH)
    if shape.isNull():
        print("Error: STEP read produced null shape.")
    else:
        obj = doc.addObject("Part::Feature", OBJECT_NAME)
        obj.Shape = shape
        obj.Label = OBJECT_NAME
        obj.addProperty("App::PropertyString", "source_step_path", "NXReplay", "")
        obj.source_step_path = STEP_PATH
        obj.addProperty("App::PropertyString", "role", "NXReplay", "")
        obj.role = "final_brep_reference"
        try:
            obj.ViewObject.Visibility = VISIBILITY
            obj.ViewObject.ShapeColor = (0.78, 0.78, 0.72)
            obj.ViewObject.Transparency = 75
        except Exception:
            pass
        doc.recompute()
        print("Success")
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Import a STEP file into FreeCAD as final B-Rep reference geometry.")
    parser.add_argument("--step_path", required=True, help="STEP/STP file path")
    parser.add_argument("--name", default="J26003_STEP_Reference", help="FreeCAD object name")
    parser.add_argument("--visibility", default="false", help="Whether the reference should be visible")
    args = parser.parse_args()

    step_path = os.path.abspath(args.step_path)
    visibility = str(args.visibility).lower() in {"1", "true", "yes", "on", "visible"}
    result = send_to_freecad(build_import_script(step_path, args.name, visibility))
    if "Success" in result or result.strip() == "":
        print(f"【执行成功】: STEP 参考几何已导入 FreeCAD: {step_path}")
    else:
        print(f"【执行失败】: {result.strip()}")
