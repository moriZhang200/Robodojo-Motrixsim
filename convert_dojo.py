"""Offline RoboDojo USD to MotrixSim visual meshes and compound collision data."""

import io
import json
import shutil
import traceback
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image
from pxr import Usd, UsdGeom, UsdShade
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
import trimesh
import vhacdx

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / ".assets/Assets/Object/RoboDojo"
TARGET = ROOT / "assets/objects"
# The remaining concave objects have fitted colliders in objects.py.
DECOMPOSE = {
    "mug": 24,
    "cup": 18,
    "bowl": 16,
    "vase": 20,
    "pen_holder": 18,
    "stackingblocks": 16,
    "cup_holder": 22,
    "toolbox": 24,
    "dustbin": 18,
    "headset": 12,
    "headset_stand": 12,
    "vertical_laptop_storage_rack": 14,
    "laptop_stand": 12,
    "factory_nut": 14,
    "broom_shovel": 14,
    "mallet_stand": 10,
    "egg_basket": 16,
    "broom": 6,
    "hammer": 6,
    "pliers": 6,
    "wrench": 6,
    "charger": 8,
    "electric_toothbrush": 4,
    "key": 5,
    "stack_base": 12,
    "mallet": 5,
    "wine_bowl": 14,
    "bread_shelf": 14,
    "vertical_coin_stand": 8,
    "piggy_bank": 32,
    "socket": 32,
    "test_tube_slot": 44,
    "key_slot": 18,
    "egg_holder": 30,
    "test_tube": 5,
    "frame": 12,
    "matryoshka_dolls": 14,
    "drawer": 12,
    "shoe": 5,
    "ball": 1,
}
TINT = {
    "aluminum": (0.65, 0.66, 0.69),
    "deep_blue": (0.07, 0.17, 0.57),
    "copper": (0.82, 0.47, 0.24),
    "black": (0.095, 0.1, 0.11),
    "yellow": (0.99, 0.78, 0.08),
    "red": (0.85, 0.10, 0.08),
    "green": (0.02, 0.7, 0.25),
    "white": (0.91, 0.92, 0.9),
    "blue": (0.15, 0.31, 0.83),
    "oak": (0.65, 0.43, 0.26),
    "steel": (0.59, 0.60, 0.62),
    "rubber": (0.14, 0.14, 0.16),
}


def write_json(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, allow_nan=False, default=float, separators=(",", ":"))
    )


def picture(ref, file, path, max_size):
    if file.suffix == ".usdz":
        with ZipFile(file) as z:
            names = z.namelist()
            key = next((x for x in names if x == ref.lstrip("./")), None)
            if not key:
                key = next((x for x in names if x.endswith("/" + Path(ref).name)), None)
            if not key:
                return False
            stream = io.BytesIO(z.read(key))
    else:
        stream = next(file.parent.rglob(Path(ref).name), None)
        if not stream:
            return False
    with Image.open(stream) as im:
        im.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
        im.convert("RGB").save(path, quality=94, subsampling=0)
    return True


def material(prim):
    mat = UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial()[0]
    name = mat.GetPath().name.lower() if mat else ""
    color = next((t for k, t in TINT.items() if k in name), (0.75, 0.73, 0.70))
    rough = 0.50
    metal = 0.12
    files = []
    transform = None
    if mat:
        for shader in Usd.PrimRange(mat.GetPrim()):
            if (
                shader.GetAttribute("info:id").Get() == "UsdTransform2d"
                or shader.GetName() == "transform_st"
            ):

                def value(key, fallback):
                    v = shader.GetAttribute("inputs:" + key).Get()
                    return fallback if v is None else v

                transform = (
                    tuple(value("scale", (1.0, 1.0))),
                    float(value("rotation", 0.0)),
                    tuple(value("translation", (0.0, 0.0))),
                )
            for prop in shader.GetAttributes():
                if not prop.HasAuthoredValue():
                    continue
                tag = prop.GetName()
                v = prop.Get()
                if (
                    tag
                    in (
                        "inputs:diffuseColor",
                        "inputs:base_color_factor",
                        "inputs:diffuse_color_constant",
                    )
                    and v is not None
                ):
                    color = np.clip(np.asarray(v)[:3], 0.002, 1) ** 0.52
                if tag in ("inputs:roughness", "inputs:roughness_factor") and v is not None:
                    rough = float(v)
                if tag in ("inputs:metallic", "inputs:metallic_factor") and v is not None:
                    metal = float(v)
                if hasattr(v, "path") and v.path.lower().endswith(
                    (".png", ".jpeg", ".jpg", ".tga", ".webp", ".tif", ".bmp")
                ):
                    label = (str(shader.GetName()) + " " + tag + " " + v.path).lower()
                    if any(
                        x in label
                        for x in [
                            "normal",
                            "roughness",
                            "metallic",
                            "_orm",
                            "emissive",
                            "_n.",
                            "occlusion",
                            "_rough",
                            "_spec",
                            "_mask",
                        ]
                    ):
                        continue
                    priority = int(
                        any(
                            x in label
                            for x in [
                                "basecolor",
                                "diffuse",
                                "albedo",
                                "base_color",
                                "color_texture",
                                "_diff",
                            ]
                        )
                    )
                    files.append((-priority, v.path))
    else:
        display = prim.GetAttribute("primvars:displayColor")
        if display and display.Get():
            color = np.array(display.Get()[0])
    return (
        tuple(np.round(color, 4)),
        round(max(0.22, min(0.92, rough)), 3),
        round(min(0.6, metal), 3),
        min(files)[1] if files else "",
        transform,
    )


def triangles(prim):
    mesh = UsdGeom.Mesh(prim)
    v = np.array(mesh.GetPointsAttr().Get(), float)
    count = np.array(mesh.GetFaceVertexCountsAttr().Get())
    idx = np.array(mesh.GetFaceVertexIndicesAttr().Get())
    primvars = UsdGeom.PrimvarsAPI(prim)
    uv = primvars.GetPrimvar("st")
    if not uv or not uv.HasValue():
        # Many scanned objects use a Blender "uv" vertex primvar.
        uv = primvars.GetPrimvar("uv")
    tex = None
    if uv and uv.HasValue():
        tex = np.asarray(uv.ComputeFlattened())
        if len(tex) == len(v) and (len(tex) != len(idx) or str(uv.GetInterpolation()) == "vertex"):
            tex = tex[idx]
        if len(tex) != len(idx) or tex.ndim != 2:
            tex = None
    # Map each triangle to its original face so USD material subsets survive triangulation.
    source = np.repeat(np.arange(len(count)), np.maximum(count - 2, 0))
    offsets = np.cumsum(count) - count
    starts = offsets[source]
    next_i = starts + 1 + np.arange(len(source)) - (np.cumsum(count - 2) - count + 2)[source]
    inds = np.stack([starts, next_i, next_i + 1], axis=1)
    if mesh.GetOrientationAttr().Get() == "leftHanded":
        inds = inds[:, ::-1]
    return v, idx[inds], source, tex[inds] if tex is not None else None


def reduce(v, f, uv, limit):
    flat = trimesh.Trimesh(v, f, process=False)
    flat.remove_unreferenced_vertices()
    if len(f) <= limit:
        return flat.vertices, flat.faces, uv
    flat.merge_vertices()
    if len(flat.faces) < limit:
        return flat.vertices, flat.faces, uv
    try:
        m = flat.simplify_quadric_decimation(face_count=limit, aggression=4)
        if len(m.faces) < 4:
            return flat.vertices, flat.faces, uv
        if uv is not None:
            corners = flat.triangles
            matches = cKDTree(corners.reshape(-1, 3)).query(m.triangles.reshape(-1, 3))[1]
            uv = uv.reshape(-1, 2)[matches].reshape(-1, 3, 2)
        return m.vertices, m.faces, uv
    except (ValueError, RuntimeError):
        return flat.vertices, flat.faces, uv


def geom_out(dest, index, v, f, uv):
    if uv is None:
        name = f"v{index}.stl"
        trimesh.Trimesh(v, f, process=False).export(dest / name)
    else:
        name = f"v{index}.obj"
        with (dest / name).open("w") as out:
            np.savetxt(out, v, fmt="v %.8g %.8g %.8g")
            np.savetxt(out, uv.reshape(-1, 2), fmt="vt %.7g %.7g")
            np.savetxt(
                out,
                np.stack((f + 1, np.arange(1, f.size + 1).reshape(-1, 3)), axis=-1).reshape(-1, 6),
                fmt="f %d/%d %d/%d %d/%d",
            )
    return name


def collision(dest, part, v, f, category):
    n = DECOMPOSE.get(category, 1)
    if category in ("conveyor", "Top_Long", "wuliangye") or not len(f):
        return []
    m = trimesh.Trimesh(v, f)
    out = []
    if n > 1 and part == "base":
        if len(m.faces) > 70000:
            m = m.simplify_quadric_decimation(face_count=45000, aggression=4)
        pieces = vhacdx.compute_vhacd(
            np.asarray(m.vertices),
            np.asarray(m.faces, dtype=np.uint32),
            maxConvexHulls=n,
            resolution=120000 if n < 15 else 265000,
            maxNumVerticesPerCH=36,
            asyncACD=False,
            minimumVolumePercentErrorAllowed=1.3,
        )
    else:
        pieces = []
    if not pieces:
        pieces = [(v, f)]
    for i, (p, _) in enumerate(pieces):
        if len(p) < 4 or np.linalg.matrix_rank(p - p.mean(0), tol=0.00002) < 3:
            continue
        try:
            ch = trimesh.convex.convex_hull(p)
            if len(ch.vertices) > 125:
                ch = ch.simplify_quadric_decimation(face_count=180, aggression=4).convex_hull
            if ch.volume < 1e-11:
                continue
            name = f"c{part}_{i}.stl"
            ch.export(dest / name)
            out.append([name, float(ch.volume)])
        except (ValueError, RuntimeError, IndexError):
            continue
    return out


def convert(file, force=False):
    folder = file.parent
    kind, cat, num = folder.relative_to(SOURCE).parts
    dest = TARGET / kind / cat / num
    if (dest / "model.json").exists() and not force:
        return
    dest.mkdir(parents=True, exist_ok=True)
    if not (folder / "metadata.json").exists():
        return
    shutil.copyfile(folder / "metadata.json", dest / "metadata.json")
    if (folder / "description.json").exists():
        shutil.copyfile(folder / "description.json", dest / "description.json")
    manifest = {"parts": {}, "joints": {}, "links": {}}
    if kind == "Fluid":
        write_json(dest / "model.json", manifest)
        return
    stage = Usd.Stage.Open(str(file))
    root = stage.GetDefaultPrim() or stage.GetPseudoRoot().GetChildren()[0]
    inv = np.linalg.inv(np.array(UsdGeom.Xformable(root).ComputeLocalToWorldTransform(0)))

    def matrix(p):
        return (np.asarray(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)) @ inv).T

    links = {}
    if kind == "Articulation":
        for p in stage.Traverse():
            if p.GetTypeName() not in ("PhysicsRevoluteJoint", "PhysicsPrismaticJoint"):
                continue
            a, b = [
                stage.GetPrimAtPath(p.GetRelationship("physics:body" + str(i)).GetTargets()[0])
                for i in (0, 1)
            ]
            tag = b.GetName()
            for node in [a, b]:
                manifest["links"][node.GetName()] = matrix(node).tolist()
            links[str(b.GetPath()) + "/"] = tag
            ax = "XYZ".index(p.GetAttribute("physics:axis").Get())
            q = p.GetAttribute("physics:localRot0").Get()
            rot = Rotation.from_quat([*q.GetImaginary(), q.GetReal()]).as_matrix()
            base = matrix(a)
            axis = base[:3, :3] @ rot[:, ax]
            anchor = base @ np.r_[p.GetAttribute("physics:localPos0").Get(), 1.0]
            slide = p.GetTypeName() == "PhysicsPrismaticJoint"
            factor = 1 if slide else np.pi / 180
            lim = [
                float(p.GetAttribute("physics:" + edge + "Limit").Get()) * factor
                for edge in ("lower", "upper")
            ]
            if not np.isfinite(lim).all():
                lim = [-np.pi, np.pi]
            start = lim[1] if cat == "SpringButton" else lim[0] if cat in ("laptop", "egg_holder") else 0
            manifest["joints"][tag] = dict(
                name=p.GetName(),
                slide=slide,
                axis=axis.tolist(),
                anchor=anchor[:3].tolist(),
                limits=lim,
                start=start,
            )
    visual = defaultdict(list)
    surfaces = defaultdict(list)
    for p in stage.Traverse():
        if not p.IsA(UsdGeom.Mesh):
            continue
        path = str(p.GetPath())
        if (
            "collisio" in path.lower()
            or UsdGeom.Mesh(p).ComputeVisibility(0) == "invisible"
            or UsdGeom.Mesh(p).ComputePurpose() == "guide"
        ):
            continue
        part = next((name for key, name in links.items() if path.startswith(key)), "base")
        v, f, inds, uv = triangles(p)
        tf = matrix(p)
        v = v @ tf[:3, :3].T + tf[:3, 3]
        if not len(f) or not np.isfinite(v).all():
            continue
        if kind == "Garment":
            np.savez_compressed(dest / "cloth.npz", points=v, triangles=f)
        surfaces[part].append((v, f))
        subsets = [s for s in p.GetChildren() if s.IsA(UsdGeom.Subset)]
        free = np.ones(len(f), bool)
        for s in subsets + [p]:
            if s == p:
                mask = free
            else:
                idx = np.asarray(s.GetAttribute("indices").Get(), int)
                mask = np.isin(inds, idx)
                free &= ~mask
            if not np.any(mask):
                continue
            mat = material(s)
            visual[(part, mat, uv is not None)].append((v, f[mask], None if uv is None else uv[mask]))
    if not surfaces:
        raise ValueError("No visual mesh")

    def combine(sections):
        verts, faces = zip(*[(s[0], s[1]) for s in sections])
        offset = np.cumsum([0] + [len(v) for v in verts[:-1]])
        return np.concatenate(verts), np.concatenate([f + i for f, i in zip(faces, offset)])

    for part, sections in surfaces.items():
        v, f = combine(sections)
        bounds = [v.min(0).tolist(), v.max(0).tolist()]
        manifest["parts"][part] = dict(
            bounds=bounds, visual=[], colliders=collision(dest, part, v, f, cat)
        )
    images = {}
    for i, ((part, (color, rough, metal, ref, transform), has_uv), sections) in enumerate(
        visual.items()
    ):
        v, f = combine(sections)
        uv = None
        tex = None
        if has_uv and ref:
            if ref not in images:
                filename = f"tex{len(images)}.jpg"
                images[ref] = (
                    filename
                    if picture(ref, file, dest / filename, 512 if kind == "Clutter" else 1024)
                    else None
                )
            tex = images[ref]
            if tex:
                uv = np.concatenate([s[2] for s in sections])
                if transform:
                    scale, angle, translate = transform
                    a = np.deg2rad(angle)
                    # USD applies scale, rotation (degrees), and translation in that order.
                    uv = (uv * scale) @ np.array(
                        [[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]
                    ) + translate
                color = (1.0, 1.0, 1.0)
        v, f, uv = reduce(v, f, uv, 8500 if kind == "Clutter" else 32000)
        if not len(f):
            continue
        name = geom_out(dest, i, v, f, uv)
        manifest["parts"][part]["visual"].append(
            dict(mesh=name, color=color, texture=tex, roughness=rough, metallic=metal)
        )
    write_json(dest / "model.json", manifest)
    print(kind, cat, num, flush=True)


if __name__ == "__main__":
    import argparse

    arg = argparse.ArgumentParser()
    arg.add_argument("patterns", nargs="*")
    arg.add_argument("--force", action="store_true")
    arg.add_argument("--part", type=str)
    opts = arg.parse_args()
    for path in sorted(SOURCE.glob("*/*/*/object.usd*")):
        if path.parent.parent.name == "camera_stand" or path.name not in ("object.usdz", "object.usd"):
            continue
        if opts.part and path.parent.parent.parent.name not in opts.part.split(","):
            continue
        if opts.patterns and path.parent.parent.name not in opts.patterns:
            continue
        try:
            convert(path, opts.force)
        except Exception:
            print("FAILED", path, flush=True)
            traceback.print_exc()
