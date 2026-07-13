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


def build_ribbon_script(config):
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


def edge_from_points(points):
    curve = Part.BSplineCurve()
    curve.interpolate(points)
    return Part.Edge(curve)


def center_height(s, t):
    mode = cfg["mode"]
    amp = float(cfg["height"])
    waves = max(1, int(cfg["waves"]))
    if mode == "arch":
        return amp * (1.0 - s * s)
    if mode == "wave":
        return amp * math.sin(2.0 * math.pi * waves * t)
    if mode == "s_curve":
        return amp * math.sin(math.pi * t)
    if mode == "twisted_wave":
        return amp * math.sin(2.0 * math.pi * waves * t)
    if mode == "flat":
        return 0.0
    raise ValueError("Unsupported mode: " + str(mode))


name = cfg["name"]
remove_existing(name)

length = float(cfg["L"])
width = float(cfg["W"])
center_x = float(cfg["x"])
center_y = float(cfg["y"])
base_z = float(cfg["z"])
samples = max(4, int(cfg["samples"]))
lateral = float(cfg["lateral"])
twist_deg = float(cfg["twist_deg"])

left_points = []
right_points = []
for idx in range(samples):
    t = idx / float(samples - 1)
    s = -1.0 + 2.0 * t
    px = center_x + s * length * 0.5
    cy = center_y + lateral * math.sin(2.0 * math.pi * t)
    cz = base_z + center_height(s, t)
    roll = math.radians(twist_deg) * math.sin(math.pi * t)
    side_z = math.sin(roll) * width * 0.5
    side_y = math.cos(roll) * width * 0.5
    left_points.append(App.Vector(px, cy - side_y, cz - side_z))
    right_points.append(App.Vector(px, cy + side_y, cz + side_z))

left_edge = edge_from_points(left_points)
right_edge = edge_from_points(right_points)
shape = Part.makeRuledSurface(left_edge, right_edge)

thickness = float(cfg["thickness"])
if abs(thickness) > 1e-9:
    shape = shape.extrude(App.Vector(0, 0, -abs(thickness)))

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
if obj.ViewObject:
    obj.ViewObject.ShapeColor = palette.get(cfg["color"], palette["amber"])
    obj.ViewObject.Transparency = 12 if abs(thickness) > 1e-9 else 45

doc.recompute()
try:
    Gui.ActiveDocument.ActiveView.viewIsometric()
    Gui.ActiveDocument.ActiveView.fitAll()
except Exception:
    pass

print("Success: ribbon")
"""


def main():
    parser = argparse.ArgumentParser(
        description="Build a semantically controlled ruled ribbon freeform surface."
    )
    parser.add_argument(
        "--mode",
        choices=["flat", "arch", "wave", "s_curve", "twisted_wave"],
        default="wave",
        help="Semantic ribbon centerline shape.",
    )
    parser.add_argument("--L", type=float, required=True, help="Ribbon length along X.")
    parser.add_argument("--W", type=float, required=True, help="Ribbon width.")
    parser.add_argument("--height", type=float, default=0.0, help="Centerline height/amplitude.")
    parser.add_argument("--x", type=float, default=0.0, help="Ribbon center X.")
    parser.add_argument("--y", type=float, default=0.0, help="Ribbon center Y.")
    parser.add_argument("--z", type=float, default=0.0, help="Ribbon base Z.")
    parser.add_argument("--samples", type=int, default=25, help="Rail sampling count.")
    parser.add_argument("--waves", type=int, default=1, help="Wave count.")
    parser.add_argument("--lateral", type=float, default=0.0, help="Sideways S-curve amplitude.")
    parser.add_argument("--twist-deg", type=float, default=0.0, help="Peak ribbon roll angle.")
    parser.add_argument("--thickness", type=float, default=0.0, help="Optional vertical thickness.")
    parser.add_argument(
        "--color",
        choices=["blue", "teal", "amber", "graphite", "clay"],
        default="amber",
    )
    parser.add_argument("--name", type=str, default="Semantic_Ribbon_Surface")

    args = parser.parse_args()
    config = {
        "mode": args.mode,
        "L": args.L,
        "W": args.W,
        "height": args.height,
        "x": args.x,
        "y": args.y,
        "z": args.z,
        "samples": args.samples,
        "waves": args.waves,
        "lateral": args.lateral,
        "twist_deg": args.twist_deg,
        "thickness": args.thickness,
        "color": args.color,
        "name": args.name,
    }
    result = send_to_freecad(build_ribbon_script(config))
    if "Success" in result or result.strip() == "":
        print(
            f"Generated {args.name}: mode={args.mode}, L={args.L}, W={args.W}, "
            f"height={args.height}, twist={args.twist_deg}."
        )
    else:
        print(f"Failed: {result.strip()}")


if __name__ == "__main__":
    main()
