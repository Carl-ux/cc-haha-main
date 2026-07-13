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


def build_surface_script(config):
    payload = json.dumps(config, ensure_ascii=True)
    return f"""
import json
import math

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


def clamp(value, low, high):
    return max(low, min(high, value))


def semantic_height(u, v):
    mode = cfg["mode"]
    amp = float(cfg["height"])
    waves_u = max(1, int(cfg["waves_u"]))
    waves_v = max(1, int(cfg["waves_v"]))
    sharpness = max(0.25, float(cfg["sharpness"]))
    tilt_x = float(cfg["tilt_x"])
    tilt_y = float(cfg["tilt_y"])

    if mode == "dome":
        r2 = u * u + v * v
        z = amp * (max(0.0, 1.0 - r2) ** sharpness)
    elif mode == "saddle":
        z = amp * 0.5 * (u * u - v * v)
    elif mode == "wave":
        z = amp * math.sin(math.pi * waves_u * (u + 1.0) * 0.5) * math.cos(
            math.pi * waves_v * (v + 1.0) * 0.5
        )
    elif mode == "fairing":
        z = amp * (0.55 * (1.0 - u * u) + 0.45 * (1.0 - v * v))
        z = max(0.0, z)
    elif mode == "bowl":
        r2 = clamp(u * u + v * v, 0.0, 1.5)
        z = -amp * (max(0.0, 1.0 - r2) ** sharpness)
    elif mode == "ramp_wave":
        z = amp * (0.55 * u + 0.45 * math.sin(math.pi * waves_v * (v + 1.0)))
    else:
        raise ValueError("Unsupported mode: " + str(mode))

    return z + tilt_x * u + tilt_y * v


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

length = float(cfg["L"])
width = float(cfg["W"])
center_x = float(cfg["x"])
center_y = float(cfg["y"])
base_z = float(cfg["z"])
samples_u = max(4, int(cfg["samples_u"]))
samples_v = max(4, int(cfg["samples_v"]))

grid = []
for row_idx in range(samples_v):
    v = -1.0 + 2.0 * row_idx / float(samples_v - 1)
    row = []
    for col_idx in range(samples_u):
        u = -1.0 + 2.0 * col_idx / float(samples_u - 1)
        px = center_x + u * length * 0.5
        py = center_y + v * width * 0.5
        pz = base_z + semantic_height(u, v)
        row.append(App.Vector(px, py, pz))
    grid.append(row)

shape, method = make_surface_shape(grid)

thickness = float(cfg["thickness"])
if abs(thickness) > 1e-9:
    shape = shape.extrude(App.Vector(0, 0, -abs(thickness)))
    method = method + "|vertical_thickness"

obj = doc.addObject("Part::Feature", name)
obj.Shape = shape
obj.Label = name

palette = dict(
    blue=(0.25, 0.55, 0.88),
    teal=(0.18, 0.68, 0.62),
    amber=(0.95, 0.62, 0.20),
    graphite=(0.25, 0.27, 0.30),
    clay=(0.72, 0.48, 0.36),
)
color = palette.get(cfg["color"], palette["teal"])
if obj.ViewObject:
    obj.ViewObject.ShapeColor = color
    obj.ViewObject.Transparency = 15 if abs(thickness) > 1e-9 else 45

doc.recompute()
try:
    Gui.ActiveDocument.ActiveView.viewIsometric()
    Gui.ActiveDocument.ActiveView.fitAll()
except Exception:
    pass

print("Success: " + method)
"""


def main():
    parser = argparse.ArgumentParser(
        description="Build a semantically controlled freeform B-spline surface."
    )
    parser.add_argument(
        "--mode",
        choices=["dome", "saddle", "wave", "fairing", "bowl", "ramp_wave"],
        default="dome",
        help="Semantic surface type.",
    )
    parser.add_argument("--L", type=float, required=True, help="Surface length in X.")
    parser.add_argument("--W", type=float, required=True, help="Surface width in Y.")
    parser.add_argument("--height", type=float, required=True, help="Semantic height/amplitude.")
    parser.add_argument("--x", type=float, default=0.0, help="Surface center X.")
    parser.add_argument("--y", type=float, default=0.0, help="Surface center Y.")
    parser.add_argument("--z", type=float, default=0.0, help="Surface base Z.")
    parser.add_argument("--samples-u", type=int, default=13, help="Samples along X.")
    parser.add_argument("--samples-v", type=int, default=9, help="Samples along Y.")
    parser.add_argument("--waves-u", type=int, default=1, help="Wave count along X.")
    parser.add_argument("--waves-v", type=int, default=1, help="Wave count along Y.")
    parser.add_argument("--sharpness", type=float, default=1.0, help="Dome/bowl falloff sharpness.")
    parser.add_argument("--tilt-x", type=float, default=0.0, help="Linear height tilt along X.")
    parser.add_argument("--tilt-y", type=float, default=0.0, help="Linear height tilt along Y.")
    parser.add_argument(
        "--thickness",
        type=float,
        default=0.0,
        help="Optional vertical thickness. Use 0 to keep it as a surface.",
    )
    parser.add_argument(
        "--color",
        choices=["blue", "teal", "amber", "graphite", "clay"],
        default="teal",
    )
    parser.add_argument("--name", type=str, default="Semantic_Freeform_Surface")

    args = parser.parse_args()
    config = {
        "mode": args.mode,
        "L": args.L,
        "W": args.W,
        "height": args.height,
        "x": args.x,
        "y": args.y,
        "z": args.z,
        "samples_u": args.samples_u,
        "samples_v": args.samples_v,
        "waves_u": args.waves_u,
        "waves_v": args.waves_v,
        "sharpness": args.sharpness,
        "tilt_x": args.tilt_x,
        "tilt_y": args.tilt_y,
        "thickness": args.thickness,
        "color": args.color,
        "name": args.name,
    }
    result = send_to_freecad(build_surface_script(config))
    if "Success" in result or result.strip() == "":
        print(
            f"Generated {args.name}: mode={args.mode}, L={args.L}, W={args.W}, "
            f"height={args.height}, thickness={args.thickness}."
        )
    else:
        print(f"Failed: {result.strip()}")


if __name__ == "__main__":
    main()
