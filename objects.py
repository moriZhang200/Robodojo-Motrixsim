"""Build task objects without putting rendering tessellation into the contact solver."""

from xml.etree import ElementTree as ET
import numpy as np
from scipy.spatial.transform import Rotation as Rot
from catalog import ASSETS

add = ET.SubElement


def fmt(x):
    return " ".join(f"{v:.10g}" for v in x)


def shapes(o, part, model, mesh):
    cat = o["category"]
    lo, hi = np.array(model["bounds"])
    c = (hi + lo) / 2
    h = (hi - lo) / 2
    xyz = np.zeros(3)
    shapes = []

    def box(size, center=xyz, angle=0):
        shapes.append(
            (
                np.prod(size) * 8,
                dict(type="box", size=fmt(size), pos=fmt(center), euler=fmt([0, 0, angle])),
            )
        )

    def cylinder(radius, half, center=xyz):
        shapes.append(
            (
                np.pi * radius**2 * half * 2,
                dict(type="cylinder", size=fmt([radius, half]), pos=fmt(center)),
            )
        )

    def ring(radius, half, z, thickness, origin=(0.0, 0.0), n=12):
        for a in np.arange(n) * (2 * np.pi / n):
            x, y = origin
            box(
                [thickness / 2, (radius - thickness / 2) * np.tan(np.pi / n) * 1.01, half],
                [x + (radius - thickness / 2) * np.cos(a), y + (radius - thickness / 2) * np.sin(a), z],
                a,
            )

    if cat in ("photo", "t_cushion", "number_card", "frame", "conveyor"):
        return []
    if cat in ("t",):
        box([0.01, 0.03, 0.0075], [-0.03, 0, 0])
        box([0.03, 0.01, 0.0075], [0.01, 0, 0])
    elif cat == "laptop" and part != "base":
        # Thin tilted screen, hinged about X. The world-aligned bounding box
        # would extend several cm through the desk when closed.
        shapes.append(
            (1, dict(type="box", size=fmt([h[0], 0.0025, 0.060]), pos=fmt(c), euler=fmt([-0.33, 0, 0])))
        )
    elif cat in (
        "block",
        "cube",
        "small_cube",
        "mahjong",
        "bread",
        "checkerboard",
        "mousemat",
        "cube_cushion",
        "keyboard",
        "laptop",
    ):
        if cat == "cube":
            box([round(h[0], 4)] * 3)
        elif cat == "block" and o["category_idx"] >= 5:
            box([(0.015, 0.0175, 0.02)[(o["category_idx"] - 5) % 3]] * 3)
        else:
            box(np.maximum(h, 0.00035), c)
    elif cat == "SpringButton" and part == "base":
        # Leave travel below the cap, which encloses the recessed housing.
        cylinder(h[0], 0.001, [*c[:2], 0.001])
    elif cat in ("coin", "chessman", "SpringButton"):
        cylinder(h[0], h[2], c)
    elif cat == "sphere":
        shapes.append((1, dict(type="sphere", size=str(h.mean()), pos=fmt(c))))
    elif cat == "factory_bolt":
        cylinder(0.0178, 0.007, [0, 0, 0.007])
        cylinder(0.0078, 0.019, [0, 0, 0.033])
    elif cat == "factory_nut":
        ring(0.018, h[2], c[2], 0.0084, n=8)
    elif cat == "basket" or (cat == "box" and o.get("type") != "cluttered") or cat == "basket_grasp":
        wall = 0.003
        top = hi[2] if cat != "basket_grasp" else lo[2] + 0.106
        half = (top - lo[2]) / 2
        box([h[0], h[1], 0.002], [*c[:2], lo[2] + 0.002])
        for sign in [-1, 1]:
            box([wall, h[1], half], [c[0] + sign * (h[0] - wall), c[1], lo[2] + half])
            box([h[0], wall, half], [c[0], c[1] + sign * (h[1] - wall), lo[2] + half])
            if cat == "basket_grasp":
                box([0.006, 0.006, (hi[2] - top) / 2], [sign * (h[0] - 0.012), 0, (hi[2] + top) / 2])
        if cat == "basket_grasp":
            box([h[0], 0.009, 0.006], [0, 0, hi[2] - 0.006])
    elif cat == "egg_basket":
        ring(0.105, 0.045, 0, 0.006)
    elif cat == "egg_holder" and part == "base":
        box([0.060, 0.060, 0.003], [0, 0, 0.003])
        for v in (-0.058, 0, 0.058):
            box([0.002, 0.060, 0.019], [v, 0, 0.021])
            box([0.060, 0.002, 0.019], [0, v, 0.021])
    elif cat == "egg_holder":
        box([0.059, 0.006, 0.057], c)
    elif cat == "toaster" and part == "base":
        slots = o["metadata"]["passive"]["functional"]
        bottom = min(slots[k]["frame"][0][2] for k in ("toast_slot1", "toast_slot2"))
        box([h[0], h[1], (bottom - lo[2]) / 2], [*c[:2], (lo[2] + bottom) / 2])
        for sign in [-1, 1]:
            box([0.011, h[1], h[2]], [c[0] + sign * (h[0] - 0.011), c[1], c[2]])
            box([h[0], 0.008, h[2]], [c[0], c[1] + sign * (h[1] - 0.008), c[2]])
        box([h[0], 0.003, h[2]], c)
    elif cat == "toaster" and o["category_idx"] == 4:
        if part == "link_0":
            # Handle outside the housing.
            box([0.011, 0.028, 0.008], [0.115, 0, 0.025])
        else:
            # The two movable racks are hollow. A single convex hull seals
            # the slot at the top, trapping the bread outside.
            box([h[0], h[1], 0.0009], [*c[:2], lo[2]])
    elif cat == "test_tube_slot":
        # Two rows of five 30 mm holes at 36 mm pitch.
        box([h[0], h[1], 0.002], [0, 0, lo[2] + 0.002])
        for x in [-0.09, -0.054, -0.018, 0.018, 0.054, 0.09]:
            box([0.002, 0.04, 0.003], [x, 0, hi[2] - 0.003])
        for y in [-0.036, 0, 0.036]:
            box([0.092, 0.002, 0.003], [0, y, hi[2] - 0.003])
        for x in (-0.097, 0.097):
            box([0.004, 0.045, h[2]], [x, 0, c[2]])
    elif cat == "test_tube" and o.get("type") != "cluttered":
        for radius, y, half in ((0.0139, 0.059, 0.043), (0.0175, 0.1095, 0.0075), (0.006, 0.008, 0.008)):
            shapes.append(
                (
                    radius**2 * half,
                    dict(
                        type="cylinder",
                        size=fmt([radius, half]),
                        pos=fmt([0, y, 0]),
                        euler=fmt([np.pi / 2, 0, 0]),
                    ),
                )
            )
    elif cat == "socket" and o.get("type") != "cluttered":
        # Three pairs of contacts in the power strip. Retain the cavities.
        box([h[0], h[1], 0.0018], [*c[:2], lo[2] + 0.0018])
        left = lo[0]
        centers = sorted(v["center"][0][:2] for v in o["metadata"]["passive"]["support"].values())
        for x, y in centers:
            for pin in [x - 0.0056, x + 0.0056]:
                right = pin - 0.0024
                box([(right - left) / 2, h[1], h[2]], [(right + left) / 2, c[1], c[2]])
                for a, b in [(lo[1], y - 0.005), (y + 0.005, hi[1])]:
                    box([0.0024, (b - a) / 2, h[2]], [pin, (a + b) / 2, c[2]])
                left = pin + 0.0024
        box([(hi[0] - left) / 2, h[1], h[2]], [(hi[0] + left) / 2, c[1], c[2]])
    elif cat == "charger" and o.get("type") != "cluttered":
        box([h[0], hi[1] / 2, h[2]], [0, hi[1] / 2, 0])
        for x in [-0.0056, 0.0056]:
            box([0.0008, 0.0076, 0.0031], [x, -0.0076, 0])
    elif cat == "stack_base":
        box([h[0], h[1], 0.004], [*c[:2], lo[2] + 0.004])
        for p in o["metadata"]["passive"]["support"].values():
            x, y, z = p["center"][0][:3]
            cylinder(0.0045, z / 2, [x, y, z / 2])
    elif cat == "key_slot":
        for sign in [-1, 1]:
            box([0.018, 0.05, 0.0275], [sign * 0.032, 0, 0.0275])
            box([0.014, 0.018, 0.0275], [0, sign * 0.032, 0.0275])
    elif cat in ("wuliangye", "wine_bottle") and o["kind"] == "Rigid":
        cylinder(0.040, 0.055, [0, 0, lo[2] + 0.055])
        cylinder(0.018, (hi[2] - lo[2] - 0.11) / 2, [0, 0, c[2] + 0.055])
    elif cat in ("cup", "wine_bowl", "pen_holder") and o.get("type") != "cluttered":
        rad = min(h[:2])
        cylinder(rad, 0.002, [*c[:2], lo[2] + 0.002])
        ring(rad, h[2], c[2], 0.003, c[:2])
    elif cat == "bowl":
        cylinder(h[0] * 0.52, 0.002, [*c[:2], lo[2] + 0.002])
        for j in range(4):
            ring(
                h[0] * (0.57 + 0.43 * (j + 1) / 4),
                h[2] / 4,
                lo[2] + h[2] * (2 * j + 1) / 4,
                0.004,
                c[:2],
                10,
            )
    elif cat == "vertical_coin_stand":
        for sign in (-1, 1):
            box([h[0], 0.002, 0.008], [0, sign * 0.004, 0])
    elif cat == "bread_shelf":
        box([h[0], h[1], 0.017], [*c[:2], -0.020])
        for x in [-0.045, -0.020, 0.005, 0.030, 0.055]:
            box([0.002, h[1], 0.020], [x, c[1], 0.017])
    elif cat == "garage" and h[2] > 0.07:
        cylinder(0.022, 0.009, [0, 0, lo[2] + 0.009])
        cylinder(0.017, h[2] - 0.01, [0, 0, c[2]])
    elif cat == "triangular_prism":
        box([h[0], 0.009, 0.0098], c)
    elif cat == "piggy_bank":
        # Hollow slot for the coin, matching the USD opening.
        for sign in [-1, 1]:
            box([0.025, 0.074, 0.055], [sign * 0.046, 0, 0.055])
            box([0.021, 0.034, 0.055], [0, sign * 0.039, 0.055])
        box([0.070, 0.074, 0.004], [0, 0, 0.004])
    else:
        for name, vol in model["colliders"]:
            shapes.append((vol, dict(type="mesh", mesh=mesh(o["folder"] / name))))
        if not shapes:
            box(np.maximum(h, 0.0004), c)
    return shapes


def add_objects(assets, world, records):
    meshes = {}

    def mesh(path):
        if path not in meshes:
            key = f"dojo_{len(meshes)}"
            meshes[path] = key
            add(assets, "mesh", name=key, file=str(path))
        return meshes[path]

    materials = set()
    for o in records:
        kind, cat, label = o["kind"], o["category"], o["label"]
        if kind in ("Garment", "Fluid"):
            continue
        model = o["model"]
        body = add(world, "body", name=label, pos=fmt(o["default_pos"]), quat=fmt(o["default_ori"]))
        moving = kind == "Rigid" or cat in ("laptop", "egg_holder")
        if moving:
            add(body, "freejoint")
        for part, spec in model["parts"].items():
            piece = body
            if part != "base":
                piece = add(body, "body", name=label + "__" + part)
                j = model["joints"][part]
                joint = dict(
                    name=label + "__" + j["name"],
                    pos=fmt(j["anchor"]),
                    axis=fmt(j["axis"]),
                    limited="true",
                    type="slide" if j["slide"] else "hinge",
                    range=fmt(np.array(j["limits"]) - j["start"]),
                    armature=".004",
                    damping=".045",
                    frictionloss=".025",
                )
                if j["slide"]:
                    joint.update(damping="3.0", frictionloss=".01", armature=".02")
                    if cat == "toaster":
                        piece.set("gravcomp", "1")
                        joint.update(damping="7", frictionloss=".09")
                    if cat == "SpringButton":
                        piece.set("gravcomp", "1")
                        joint.update(stiffness="185", damping="5", springref="0")
                add(piece, "joint", **joint)
            for v in spec["visual"]:
                key = mesh(o["folder"] / v["mesh"])
                if key not in materials:
                    color = v["color"]
                    kwargs = {}
                    if v["texture"]:
                        add(assets, "texture", name=key, type="2d", file=str(o["folder"] / v["texture"]))
                        kwargs["texture"] = key
                    if cat == "t_cushion":
                        color = [0.48, 0.52, 0.57]
                    add(
                        assets,
                        "material",
                        name=key,
                        rgba=fmt([*color, 1]),
                        roughness=str(v["roughness"]),
                        metallic=str(v["metallic"]),
                        **kwargs,
                    )
                    materials.add(key)
                add(
                    piece,
                    "geom",
                    type="mesh",
                    mesh=key,
                    material=key,
                    contype="0",
                    conaffinity="0",
                    mass="0",
                )
            solids = shapes(o, part, spec, mesh)
            volume = sum(x for x, _ in solids)
            mass = float(o["physics"].get("mass") or 0.1)
            if part != "base":
                mass = 0.035 if cat == "SpringButton" else 0.065
            for vol, s in solids:
                options = {}
                if cat in ("block", "cube", "small_cube", "mahjong", "chessman"):
                    options = dict(friction="1 .005 .0001", solref=".005 1", solimp=".97 .995 .001")
                elif cat != "t":
                    options = dict(friction=".73 .002 .0001", solref=".006 1", solimp=".96 .995 .001")
                if kind == "Articulation":
                    # No housing-to-slider self-contact. Preserve contacts
                    # against the table, both X5 hands and task objects.
                    options.update(contype="8", conaffinity="7")
                add(piece, "geom", **s, **options, mass=str(mass * vol / volume), group="3")
        if kind == "Dynamic":
            belt = add(world, "body", name="belt_slide", pos="0 .175 .738")
            add(belt, "joint", name="belt_axis", type="slide", axis="1 0 0")
            add(
                belt,
                "geom",
                type="box",
                size="2.05 .451 .024",
                mass="100",
                group="3",
                friction="1 .005 .0001",
            )


def franka(assets, world, motors):
    robot = ET.parse(ASSETS / "franka/panda.urdf")
    links = {
        "panda_link0": add(world, "body", name="panda_link0", pos="0 .6 .765", euler="0 0 -1.570796327")
    }
    for j in robot.iter("joint"):
        parent = j.find("parent").get("link")
        name = j.find("child").get("link")
        if parent not in links or not name.startswith("panda_"):
            continue
        origin = j.find("origin")
        rot = Rot.from_euler("xyz", np.fromstring(origin.get("rpy", "0 0 0"), sep=" "))
        b = add(
            links[parent],
            "body",
            name=name,
            pos=origin.get("xyz", "0 0 0"),
            quat=fmt(rot.as_quat(scalar_first=True)),
            gravcomp="1",
        )
        links[name] = b
        if j.get("type") == "fixed":
            continue
        finger = "finger" in name
        joint = j.get("name")
        add(
            b,
            "joint",
            name=joint,
            type="slide" if finger else "hinge",
            axis=j.find("axis").get("xyz"),
            armature=".003" if finger else ".03",
        )
        add(
            motors,
            "position",
            name=joint,
            joint=joint,
            kp="2000" if finger else "8000",
            kv="25" if finger else "65",
        )
    for n, b in links.items():
        path = ASSETS / f"franka/meshes/{n}_visuals_{n}.obj"
        if not path.exists():
            continue
        add(assets, "mesh", name=n, file=str(path))
        add(
            b,
            "geom",
            type="mesh",
            mesh=n,
            material="anodized" if "finger" in n or n.endswith(("2", "4", "7")) else "porcelain",
            mass=".04" if "finger" in n else ".28",
            contype="0",
            conaffinity="0",
        )
        if "finger" in n:
            sign = 1 if "left" in n else -1
            add(
                b,
                "geom",
                type="box",
                pos=fmt([0, sign * 0.004, 0.0435]),
                size=".010 .004 .01035",
                mass="0",
                group="3",
                friction="2 .006 .0001",
                solref=".005 1",
                solimp=".97 .995 .001",
            )
