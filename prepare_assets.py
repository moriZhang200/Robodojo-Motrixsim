"""Offline-only conversion of the public RoboDojo USD / GLB assets for MotrixSim."""

import shutil
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import trimesh
from pxr import Usd, UsdGeom

BASE = Path(__file__).resolve().parent
SRC = BASE / ".assets/Assets"
V = BASE / "assets/visual"
V.mkdir(exist_ok=True)
for src in (SRC / "Material/material_0122").glob("*.png"):
    shutil.copyfile(src, V / src.name)
shutil.copyfile(SRC / "Material/material_0564/fineline_diff.jpg", V / "floor.jpg")


def mesh_data(prim):
    mesh = UsdGeom.Mesh(prim)
    matrix = np.array(mesh.ComputeLocalToWorldTransform(0))
    vertices = np.array(mesh.GetPointsAttr().Get()) @ matrix[:3, :3] + matrix[3, :3]
    if not np.all(np.array(mesh.GetFaceVertexCountsAttr().Get()) == 3):
        raise ValueError(prim.GetPath())
    faces = np.array(mesh.GetFaceVertexIndicesAttr().Get()).reshape(-1, 3)
    return vertices, faces


# Keep the original per-corner UVs and rounded edges. Collision uses the
# canonical bounding boxes separately, independent of mesh tessellation.
for f in sorted(SRC.glob("Object/RoboDojo/Rigid/block/*/object.usdz")):
    i = int(f.parent.name)
    stage = Usd.Stage.Open(str(f))
    visual = stage.GetPrimAtPath("/World/visual")
    p, tri = mesh_data(visual)
    uv = np.array(visual.GetAttribute("primvars:st").Get())
    assert len(uv) == tri.size
    name = (
        stage.GetPrimAtPath("/World/Looks/mat0/baseColorTex").GetAttribute("inputs:texture").Get().path
    )
    tex = V / f"block_{i}{Path(name).suffix}"
    with ZipFile(f) as z:
        tex.write_bytes(z.read(name.removeprefix("./")))
    with (V / f"block_{i}.obj").open("w") as out:
        for x, y, z in p:
            out.write(f"v {x:.8f} {y:.8f} {z:.8f}\n")
        for u, v in uv:
            out.write(f"vt {u:.7f} {v:.7f}\n")
        for j, face in enumerate(tri):
            out.write("f " + " ".join(f"{vi + 1}/{j * 3 + k + 1}" for k, vi in enumerate(face)) + "\n")
    print(i, np.ptp(p, axis=0), tex.name, flush=True)

stage = Usd.Stage.Open(str(SRC / "Object/RoboDojo/Geometry/camera_stand/00000/object.usd"))
for i, prim in enumerate(p for p in stage.Traverse() if p.IsA(UsdGeom.Mesh)):
    if i < 3:
        p, tri = mesh_data(prim)
        trimesh.Trimesh(p, tri).export(V / f"stand{i}.stl")

for name in ("camera", "camera_base"):
    mesh = trimesh.load_scene(SRC / f"Robots/x5/meshes/{name}.glb").to_geometry()
    if len(mesh.faces) > 25000:
        mesh.merge_vertices(merge_tex=True, merge_norm=True)
        mesh = mesh.simplify_quadric_decimation(face_count=25000, aggression=3)
    mesh.export(V / (name + ".stl"))
