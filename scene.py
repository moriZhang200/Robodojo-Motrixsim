"""MotrixSim model for local ARX X5 tabletop practice. SI units, MJCF wxyz."""

import json
from pathlib import Path
from xml.etree import ElementTree as ET

import motrixsim as mx
import numpy as np
import yaml
from catalog import records as scene_records
from objects import add_objects, franka
from scipy.spatial.transform import Rotation as Rot

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
ROOM_LIGHTS = json.loads((ASSETS / "rooms.json").read_text())
ROBOT = ASSETS / "x5"
URDF = ET.parse(ROBOT / "X5A.urdf")
ROBOT_CONFIG = yaml.safe_load((ROBOT / "robot_config.yml").read_text())
SIDES = ("left", "right")
BASES = np.array([[-0.3, -0.45, 0.765], [0.3, -0.45, 0.765]])
BASE_ROT = Rot.from_euler("z", 90, degrees=True)
CAMERAS = ("cam_head", "cam_left_wrist", "cam_right_wrist")
VISUAL = ASSETS / "visual"
DT = 0.002
TCP = np.array([0.149335, -0.000002, -0.000854])
OPEN = ROBOT_CONFIG["gripper_scale"][1]
FINGER_MIN = ROBOT_CONFIG["gripper_scale"][0]
add = ET.SubElement


def fmt(v):
    return " ".join(f"{x:.10g}" for x in v)


def xyz(e, k="xyz"):
    return np.fromstring(e.get(k), sep=" ")


def quat(rot):
    return fmt(rot.as_quat(scalar_first=True))


def channels():
    for i in range(1, 9):
        j = URDF.find(f"joint[@name='joint{i}']")
        origin = j.find("origin")
        yield (
            j.find("parent").get("link"),
            j.find("child").get("link"),
            xyz(origin),
            Rot.from_euler("xyz", xyz(origin, "rpy")),
            xyz(j.find("axis")),
            [float(j.find("limit").get(k)) for k in ("lower", "upper")],
        )


JOINTS = list(channels())


def add_arm(world, motors, side):
    idx = SIDES.index(side)
    # Separate masks let the two arms and the table collide without false
    # self contacts at the folded home pose of the simplified collision model.
    mask = str(2 << idx)
    other = str(1 | (4 >> idx))
    parent = add(world, "body", name=side + "_base_link", pos=fmt(BASES[idx]), quat=quat(BASE_ROT))
    add(parent, "geom", type="mesh", mesh="base_link", material="anodized", contype="0", conaffinity="0")
    links = {"base_link": parent}
    for n, (prev, name, p, r, axis, limits) in enumerate(JOINTS, start=1):
        finger = n > 6
        joint = f"{side}_joint{n}"
        b = add(links[prev], "body", name=side + "_" + name, pos=fmt(p), quat=quat(r), gravcomp="1")
        links[name] = b
        inert = URDF.find(f"link[@name='{name}']/inertial")
        inertia = inert.find("inertia")
        add(
            b,
            "inertial",
            mass=inert.find("mass").get("value"),
            pos=inert.find("origin").get("xyz"),
            fullinertia=" ".join(inertia.get("i" + k) for k in ("xx", "yy", "zz", "xy", "xz", "yz")),
        )
        add(
            b,
            "joint",
            name=joint,
            type="slide" if finger else "hinge",
            axis=fmt(axis),
            limited="true",
            range=fmt(limits),
            armature="0" if finger else ".01",
        )
        add(
            b,
            "geom",
            type="mesh",
            mesh=name,
            material="porcelain" if n == 3 else "anodized",
            contype="0" if finger else mask,
            conaffinity="0" if finger else other,
        )
        if finger:
            sign = 1 if n == 7 else -1
            # Contact surfaces fitted to the terminal, flat section of the X5 STL.
            for cx, cy, hx, hy, hz in [
                (0.0635, 0.0225, 0.0075, 0.002, 0.008),
                (0.031, 0.010, 0.025, 0.004, 0.012),
            ]:
                add(
                    b,
                    "geom",
                    type="box",
                    pos=fmt([cx, -sign * cy, -0.00065]),
                    size=fmt([hx, hy, hz]),
                    contype=mask,
                    conaffinity=other,
                    group="3",
                    rgba="0 0 0 0",
                    friction="1.8 .005 .0001",
                    solref=".005 1",
                    solimp=".97 .995 .001",
                )
        if n == 6:
            # Nominal optical frame relative to link6, from the dual-X5 reset.
            wr = BASE_ROT.inv() * Rot.from_euler("x", 60, degrees=True)
            add(
                b,
                "camera",
                name=f"cam_{side}_wrist",
                pos=".084842 0 .05094",
                quat=quat(wr),
                fovy="62.3035",
                resolution="480 360",
            )
            mount = Rot.from_euler("z", -np.pi)
            housing = mount * Rot.from_euler("xyz", [0, 0.3491, np.pi]) * Rot.from_euler("z", -np.pi / 2)
            add(
                b,
                "geom",
                type="mesh",
                mesh="camera_base",
                pos=".057 0 0",
                quat=quat(mount),
                material="anodized",
                contype=mask,
                conaffinity=other,
            )
            add(
                b,
                "geom",
                type="mesh",
                mesh="camera",
                pos=".0845 0 .05",
                quat=quat(housing),
                rgba=".85 .86 .87 1",
                contype=mask,
                conaffinity=other,
            )
        add(
            motors,
            "position",
            name=joint,
            joint=joint,
            kp="2300" if finger else "4400",
            kv="100" if finger else "40",
            forcelimited="true",
            forcerange="-100 100",
        )


def read_layout(task, number):
    return json.loads((ASSETS / "layouts" / f"{task}_{number}.json").read_text())


def blocks(layout):
    return sorted(
        (b for v in layout["Rigid"].values() for b in v if "label" in b), key=lambda b: b["label"]
    )


def build(layout, records=None, support=False):
    records = scene_records(layout) if records is None else records
    root = ET.Element("mujoco", model="RoboDojo X5")
    add(root, "compiler", angle="radian")
    add(root, "option", timestep=str(DT), gravity="0 0 -9.81", iterations="40")
    assets = add(root, "asset")
    for mesh in sorted((ROBOT / "meshes").glob("*.STL")):
        add(assets, "mesh", name=mesh.stem, file=str(mesh))
    for mesh in sorted(VISUAL.glob("*.stl")):
        add(assets, "mesh", name=mesh.stem, file=str(mesh))

    def texture(name, path):
        add(assets, "texture", name=name, type="2d", file=str(path))

    for name in ("BaseColor", "N", "ORM"):
        texture(name, VISUAL / ("Mahogany_Planks_" + name + ".png"))
    texture("floor", VISUAL / "floor.jpg")
    add(assets, "material", name="floor", texture="floor", texrepeat="4 4", rgba=".98 .99 .98 1")
    add(assets, "material", name="wood", texture="BaseColor", rgba=".66 .65 .66 1", roughness=".76")
    add(assets, "material", name="anodized", rgba=".042 .044 .050 1", roughness=".31", metallic=".38")
    add(assets, "material", name="porcelain", rgba=".83 .85 .86 1", roughness=".42", metallic=".15")
    world = add(root, "worldbody")
    add(
        world,
        "light",
        pos="-.4 -.5 2.3",
        dir=".94 -.89 -1",
        directional="true",
        diffuse=".56 .58 .6",
        specular=".16 .16 .16",
    )
    add(
        world,
        "light",
        name="softbox",
        pos="-1.44 1.83 2.42",
        dir=".24 -.24 -1",
        directional="false",
        castshadow="false",
        diffuse="1 .98 .94",
    )
    for name, position in [("ceiling", ".06 -.18 2.32"), ("wall_light", "-.39 2.95 .70")]:
        add(
            world,
            "light",
            name=name,
            pos=position,
            dir="0 0 -1",
            directional="false",
            castshadow="false",
            diffuse=".95 .97 1",
        )
    add(
        world,
        "camera",
        name="cam_head",
        pos="0 -.41 1.308",
        quat=quat(Rot.from_euler("x", 30, degrees=True)),
        fovy="79.58521",
        resolution="800 600",
    )
    room = layout.get("Room", {})
    ceiling = ROOM_LIGHTS.get(room.get("default"))
    if ceiling:
        scale = np.array(room["scale"])
        center = scale * ceiling["position"] + room["default_pos"]
        add(
            world,
            "light",
            name="room_area",
            pos=fmt(center),
            dir="0 0 -1",
            castshadow="false",
            diffuse=fmt(ceiling["color"]),
        )
    table = layout.get("Table")
    if table:
        mat = "wood"
        table_file = ASSETS / "tables" / (table["default"] + ".jpg")
        if table_file.is_file():
            texture("variation", table_file)
            add(
                assets,
                "material",
                name="variation",
                texture="variation",
                rgba=".95 .94 .94 1",
                roughness=".67",
            )
            mat = "variation"
        elif table["default"] != "material_0122":
            tone = ".78 .59 .28" if table["default"] == "material_0392" else ".53 .55 .58"
            add(assets, "material", name="variation", rgba=tone + " 1", roughness=".5", metallic=".69")
            mat = "variation"
        add(
            world,
            "geom",
            type="box",
            name="table",
            size=fmt(np.array(table["scale"]) / 2),
            pos=fmt(table["default_pos"]),
            material=mat,
            conaffinity="7",
            friction=".75 .005 .0001",
        )
    ground_name = layout.get("Ground", {}).get("materials", {}).get("default", "")
    ground_file = ASSETS / "floors" / (ground_name + ".jpg")
    material = "floor"
    if ground_file.exists():
        material = "ground"
        texture(material, ground_file)
        add(
            assets,
            "material",
            name=material,
            texture=material,
            texrepeat="4 4",
            rgba=".92 .92 .92 1",
            roughness=".53",
        )
    add(world, "geom", type="box", size="3 3 .05", pos="0 0 -.05", material=material, conaffinity="7")
    for x, y, w, d in [(0, 2.48, 3, 0.05), (-2.32, 0, 0.05, 3), (2.32, 0, 0.05, 3)]:
        add(
            world,
            "geom",
            type="box",
            size=fmt([w, d, 1.6]),
            pos=fmt([x, y, 1]),
            rgba=".89 .88 .86 1",
            contype="0",
            conaffinity="0",
        )
    add(
        world,
        "geom",
        type="box",
        size="1.16 .012 1.58",
        pos="0 2.411 1.45",
        quat=".707107 0 .707107 0",
        material="backdrop",
        contype="0",
        conaffinity="0",
    )
    add(assets, "material", name="backdrop", texture="floor", texrepeat="2 1", rgba="1 .98 .91 1")
    for x in [-2.25, 2.25]:
        add(
            world,
            "geom",
            type="box",
            size="1.15 1.49 .012",
            pos=fmt([x, 1.0, 1.49]),
            quat=".707107 0 .707107 0",
            material="backdrop",
            contype="0",
            conaffinity="0",
        )
    add(assets, "material", name="stand_base", rgba=".003 .003 .003 1", roughness="0.96", metallic="0")
    stand = layout["Geometry"]["camera_stand"][0]
    for i in range(3):
        add(
            world,
            "geom",
            type="mesh",
            mesh=f"stand{i}",
            pos=fmt(stand["default_pos"]),
            quat=fmt(stand["default_ori"]),
            material="stand_base" if i == 0 else "porcelain",
            contype="0",
            conaffinity="0",
        )
    motors = add(root, "actuator")
    for side in SIDES:
        add_arm(world, motors, side)
    if support:
        franka(assets, world, motors)
    add_objects(assets, world, records)
    msd = mx.msd.from_str(ET.tostring(root, encoding="unicode"), file_path=str(ROOT / "scene.xml"))
    wood = msd.assets.materials["wood"]
    layers = []
    for name, role in [("N", mx.msd.MaterialRole.Normal), ("ORM", mx.msd.MaterialRole.Orm)]:
        msd.assets.textures[name].color_space = mx.msd.ColorSpace.Linear
        layer = mx.msd.Layer()
        layer.texture_name, layer.role = name, role
        layers.append(layer)
    wood.layers = layers
    msd.visual.dir_shadow_size = 2048
    msd.visual.disable_near_clip = True
    msd.visual.ambient_light.brightness = 3750.0
    msd.visual.head_light.luminous_power = 180.0
    msd.assets.materials["anodized"].both_side = True
    key = msd.hierarchy.lights[0]
    daylight = mx.msd.DirectionalLightDesc()
    daylight.illuminance = 4200.0
    key.type_ = mx.msd.LightType.directional(daylight)
    fill = msd.hierarchy.lights[1]
    source = mx.msd.PointLightDesc()
    source.radius, source.intensity, source.range = 0.84, 92000, 6.0
    fill.type_ = mx.msd.LightType.point(source)
    for light, energy, radius, distance in [(2, 119000, 0.52, 4.0), (3, 460000, 1.14, 2.2)]:
        bulb = mx.msd.PointLightDesc()
        bulb.radius, bulb.intensity, bulb.range = radius, energy, distance
        msd.hierarchy.lights[light].type_ = mx.msd.LightType.point(bulb)
    if ceiling:
        light = msd.hierarchy.lights[4]
        area = mx.msd.RectLightDesc()
        area.width, area.height = scale[:2] * ceiling["size"]
        area.intensity = ceiling["intensity"]
        area.normalize = ceiling["normalize"]
        area.range = 6.0
        light.type_ = mx.msd.LightType.rect(area)
    wood.reflectance = 0.46
    wood.ior = 1.60
    msd.assets.materials["stand_base"].reflectance = 0.02
    msd.assets.materials["floor"].roughness = 0.35
    msd.assets.materials["floor"].reflectance = 0.72
    msd.assets.materials["backdrop"].roughness = 0.66
    msd.assets.materials["backdrop"].emissive = [0.136, 0.125, 0.103, 1.0]
    msd.assets.materials["backdrop"].emissive_intensity = 0.7
    msd.assets.materials["anodized"].reflectance = 0.29
    msd.assets.materials["porcelain"].reflectance = 0.40
    key.shadow_depth_bias = 0.0005
    key.shadow_normal_bias = 0.35
    for cam in [
        *msd.hierarchy.cameras,
        *(msd.find_body(s + "_base_link").find_camera(f"cam_{s}_wrist") for s in SIDES),
    ]:
        cam.render_target = mx.msd.RenderTarget.Image
        cam.znear, cam.zfar = 0.01, 6.0
    for key in msd.assets.materials:
        if str(key).startswith("dojo_"):
            msd.assets.materials[key].both_side = True
    return msd.build()
