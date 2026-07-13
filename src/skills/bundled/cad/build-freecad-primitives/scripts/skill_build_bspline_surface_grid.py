import argparse
import json
import socket


def send_to_freecad(code):
    try:
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client.connect(("127.0.0.1", 10430))
        client.send(code.encode("utf-8"))
        response = client.recv(4096).decode("utf-8")
        client.close()
        return response
    except Exception as exc:
        return f"Error: unable to connect to FreeCAD. {exc}"


def build_grid_surface_script(config):
    payload = json.dumps(config, ensure_ascii=True)
    return f"""
import json

import FreeCAD as App
import FreeCADGui as Gui
import Part


cfg = json.loads({payload!r})

doc = App.activeDocument()
if not doc:
    doc = App.newDocument("Master_Agent_Workspace")


def remove_existing(label):
    old = doc.getObject(label)
    if not old:
        for item in doc.Objects:
            if item.Label == label:
                old = item
                break
    if old:
        doc.removeObject(old.Name)


def edge_from_points(points):
    curve = Part.BSplineCurve()
    curve.interpolate(points)
    return Part.Edge(curve)


def make_surface_shape(grid):
    try:
        surface = Part.BSplineSurface()
        surface.interpolate(grid)
        return surface.toShape(), "bspline_surface"
    except Exception as exc:
        faces = []
        for row_idx in range(len(grid) - 1):
            edge_a = edge_from_points(grid[row_idx])
            edge_b = edge_from_points(grid[row_idx + 1])
            faces.append(Part.makeRuledSurface(edge_a, edge_b))
        if not faces:
            raise
        return Part.makeCompound(faces), "ruled_strip_fallback: " + str(exc)


name = cfg["name"]
remove_existing(name)

raw_grid = cfg["points"]
if len(raw_grid) < 2 or any(len(row) < 2 for row in raw_grid):
    raise ValueError("points must be a 2D grid with at least 2x2 points")

grid = []
for row in raw_grid:
    grid.append([App.Vector(float(p[0]), float(p[1]), float(p[2])) for p in row])

shape, method = make_surface_shape(grid)

thickness = float(cfg["thickness"])
if abs(thickness) > 1e-9:
    shape = shape.extrude(App.Vector(0, 0, -abs(thickness)))
    method = method + "|vertical_thickness"

obj = doc.addObject("Part::Feature", name)
obj.Shape = shape
obj.Label = name

if obj.ViewObject:
    obj.ViewObject.ShapeColor = (0.40, 0.62, 0.92)
    obj.ViewObject.Transparency = 15 if abs(thickness) > 1e-9 else 45

doc.recompute()
try:
    Gui.ActiveDocument.ActiveView.viewIsometric()
    Gui.ActiveDocument.ActiveView.fitAll()
except Exception:
    pass

print("Success: " + method)
"""


def parse_points(value):
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc
    if not isinstance(parsed, list):
        raise argparse.ArgumentTypeError("points must be a JSON 2D list")
    return parsed


def main():
    parser = argparse.ArgumentParser(
        description="Build a B-spline surface from an explicit 2D point grid."
    )
    parser.add_argument(
        "--points",
        type=parse_points,
        required=True,
        help="JSON 2D grid: [[[x,y,z], ...], [[x,y,z], ...], ...].",
    )
    parser.add_argument("--thickness", type=float, default=0.0, help="Optional vertical thickness.")
    parser.add_argument("--name", type=str, default="BSpline_Surface_Grid")

    args = parser.parse_args()
    config = {
        "points": args.points,
        "thickness": args.thickness,
        "name": args.name,
    }
    result = send_to_freecad(build_grid_surface_script(config))
    if "Success" in result or result.strip() == "":
        rows = len(args.points)
        cols = len(args.points[0]) if rows else 0
        print(f"Generated {args.name}: grid={rows}x{cols}, thickness={args.thickness}.")
    else:
        print(f"Failed: {result.strip()}")


if __name__ == "__main__":
    main()
