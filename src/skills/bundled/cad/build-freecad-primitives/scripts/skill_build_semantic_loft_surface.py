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


def build_loft_script(config):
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


def section_scale(t):
    mode = cfg["mode"]
    s = -1.0 + 2.0 * t
    if mode == "duct":
        return 1.0, 1.0
    if mode == "funnel":
        scale = 0.55 + 0.90 * t
        return scale, scale
    if mode == "waisted":
        scale = 0.72 + 0.28 * abs(s)
        return scale, scale
    if mode == "wing":
        return 1.0 - 0.18 * abs(s), 0.30 + 0.70 * (1.0 - s * s)
    if mode == "organic":
        scale_y = 1.0 + 0.18 * math.sin(2.0 * math.pi * t)
        scale_z = 1.0 + 0.22 * math.cos(2.0 * math.pi * t + 0.5)
        return scale_y, scale_z
    raise ValueError("Unsupported mode: " + str(mode))


def center_offset(t):
    s = -1.0 + 2.0 * t
    path = cfg["path"]
    camber = float(cfg["camber"])
    lateral = float(cfg["lateral"])
    if path == "straight":
        return 0.0, 0.0
    if path == "arc":
        return 0.0, camber * math.sin(math.pi * t)
    if path == "s_curve":
        return lateral * math.sin(2.0 * math.pi * t), camber * math.sin(math.pi * t)
    if path == "ramp":
        return 0.0, camber * s
    raise ValueError("Unsupported path: " + str(path))


def make_section(x_pos, t):
    width = float(cfg["W"])
    height = float(cfg["H"])
    points = max(12, int(cfg["points_per_section"]))
    scale_y, scale_z = section_scale(t)
    y_off, z_off = center_offset(t)
    twist = math.radians(float(cfg["twist_deg"])) * (-0.5 + t)
    cos_t = math.cos(twist)
    sin_t = math.sin(twist)
    ry = width * 0.5 * scale_y
    rz = height * 0.5 * scale_z
    section_points = []
    for idx in range(points):
        angle = 2.0 * math.pi * idx / float(points)
        local_y = ry * math.cos(angle)
        local_z = rz * math.sin(angle)
        rot_y = local_y * cos_t - local_z * sin_t
        rot_z = local_y * sin_t + local_z * cos_t
        section_points.append(
            App.Vector(
                float(cfg["x"]) + x_pos,
                float(cfg["y"]) + y_off + rot_y,
                float(cfg["z"]) + z_off + rot_z,
            )
        )
    section_points.append(section_points[0])
    return Part.makePolygon(section_points)


name = cfg["name"]
remove_existing(name)

length = float(cfg["L"])
sections = max(3, int(cfg["sections"]))
wires = []
for idx in range(sections):
    t = idx / float(sections - 1)
    x_pos = -0.5 * length + t * length
    wires.append(make_section(x_pos, t))

shape = Part.makeLoft(wires, bool(cfg["solid"]), bool(cfg["ruled"]), False)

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
    obj.ViewObject.ShapeColor = palette.get(cfg["color"], palette["blue"])
    obj.ViewObject.Transparency = 5 if bool(cfg["solid"]) else 40

doc.recompute()
try:
    Gui.ActiveDocument.ActiveView.viewIsometric()
    Gui.ActiveDocument.ActiveView.fitAll()
except Exception:
    pass

print("Success: loft")
"""


def main():
    parser = argparse.ArgumentParser(
        description="Build a semantically controlled loft surface or closed loft solid."
    )
    parser.add_argument(
        "--mode",
        choices=["duct", "funnel", "waisted", "wing", "organic"],
        default="duct",
        help="Semantic section scaling pattern.",
    )
    parser.add_argument(
        "--path",
        choices=["straight", "arc", "s_curve", "ramp"],
        default="straight",
        help="Semantic centerline path.",
    )
    parser.add_argument("--L", type=float, required=True, help="Loft length along X.")
    parser.add_argument("--W", type=float, required=True, help="Base section width.")
    parser.add_argument("--H", type=float, required=True, help="Base section height.")
    parser.add_argument("--x", type=float, default=0.0, help="Loft center X.")
    parser.add_argument("--y", type=float, default=0.0, help="Loft center Y.")
    parser.add_argument("--z", type=float, default=0.0, help="Loft center Z.")
    parser.add_argument("--sections", type=int, default=7, help="Number of loft sections.")
    parser.add_argument("--points-per-section", type=int, default=32, help="Profile resolution.")
    parser.add_argument("--camber", type=float, default=0.0, help="Vertical centerline bend.")
    parser.add_argument("--lateral", type=float, default=0.0, help="Lateral centerline bend.")
    parser.add_argument("--twist-deg", type=float, default=0.0, help="Total semantic twist.")
    parser.add_argument("--solid", action="store_true", help="Create a closed loft solid.")
    parser.add_argument("--ruled", action="store_true", help="Use ruled loft instead of smooth loft.")
    parser.add_argument(
        "--color",
        choices=["blue", "teal", "amber", "graphite", "clay"],
        default="blue",
    )
    parser.add_argument("--name", type=str, default="Semantic_Loft_Surface")

    args = parser.parse_args()
    config = {
        "mode": args.mode,
        "path": args.path,
        "L": args.L,
        "W": args.W,
        "H": args.H,
        "x": args.x,
        "y": args.y,
        "z": args.z,
        "sections": args.sections,
        "points_per_section": args.points_per_section,
        "camber": args.camber,
        "lateral": args.lateral,
        "twist_deg": args.twist_deg,
        "solid": args.solid,
        "ruled": args.ruled,
        "color": args.color,
        "name": args.name,
    }
    result = send_to_freecad(build_loft_script(config))
    if "Success" in result or result.strip() == "":
        body_type = "solid" if args.solid else "surface"
        print(f"Generated {args.name}: {args.mode} {body_type}, path={args.path}.")
    else:
        print(f"Failed: {result.strip()}")


if __name__ == "__main__":
    main()
