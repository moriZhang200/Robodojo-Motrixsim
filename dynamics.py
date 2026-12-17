"""Special interactions coupled to the MotrixSim robot and object poses."""

import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
from scipy.sparse import csr_matrix
import motrixsim as mx


def world(s, name):
    val = s.model.get_link(name).get_pose(s.data).astype(float)
    return val[:3], Rotation.from_quat(val[3:])


class Cloth:
    """Position-based solver on a coarse set of nodes with the original USD surface."""

    def __init__(self, o):
        with np.load(o["folder"] / "cloth.npz") as mesh:
            self.local = mesh["points"]
            self.faces = mesh["triangles"].astype(np.int32)
        # Cluster the two plies of the flattened shirt. Preserve original vertex
        # indices because the reward functions refer to specific seams.
        xy = self.local[:, :2]
        bins = np.round(xy / 0.016).astype(int)
        _, idx, group = np.unique(bins, axis=0, return_index=True, return_inverse=True)
        x = np.column_stack([np.bincount(group, v) / np.bincount(group) for v in xy.T])
        dist, ids = cKDTree(x).query(xy, k=4)
        w = 1 / (dist**2 + 0.000006)
        w /= w.sum(1, keepdims=True)
        self.skin = csr_matrix(
            (w.ravel(), (np.repeat(np.arange(len(xy)), 4), ids.ravel())), shape=(len(xy), len(x))
        )
        pose = Rotation.from_quat(o["default_ori"], scalar_first=True)
        self.xyz = pose.apply(np.c_[x, np.zeros(len(x))]) + o["default_pos"]
        self.xyz[:, 2] = 0.768
        self.prev = self.xyz.copy()
        edge = cKDTree(x).query_pairs(0.026, output_type="ndarray")
        self.a, self.b = edge.T
        self.length = np.linalg.norm(x[self.a] - x[self.b], axis=1)
        idx = np.arange(len(edge))
        self.scatter = csr_matrix(
            (np.tile([1.0, -1.0], len(edge)), (edge.ravel(), np.repeat(idx, 2))),
            shape=(len(x), len(edge)),
        )
        self.weight = 0.88 / np.maximum(np.bincount(edge.ravel(), minlength=len(x)), 1)[:, None]
        self.held = [None, None]
        self.points = self.skin @ self.xyz
        self.points[:, 2] += 0.018 * self.local[:, 2]

    def advance(self, s):
        pins = []
        for arm in (0, 1):
            p, r = s.tcp(arm)
            gap = sum(s.data.dof_pos[arm * 8 + 6 : arm * 8 + 8])
            if gap > 0.039:
                self.held[arm] = None
            elif gap < 0.024 and self.held[arm] is None:
                d = np.linalg.norm(self.xyz - p, axis=1)
                if d.min() < 0.025:
                    near = np.where(d < d.min() + 0.015)[0]
                    self.held[arm] = (near, r.inv().apply(self.xyz[near] - p))
            if self.held[arm] is not None:
                idx, delta = self.held[arm]
                pins.append((idx, p + r.apply(delta)))
        x = self.xyz
        v = (x - self.prev) * 0.965
        table = x[:, 2] < 0.7685
        v[table, :2] *= 0.32
        self.prev = x.copy()
        x += v
        x[:, 2] -= 0.000981
        for _ in range(9):
            delta = x[self.b] - x[self.a]
            diff = 1 - self.length / np.maximum(1e-6, np.sqrt(np.sum(delta * delta, axis=1)))
            x += self.weight * (self.scatter @ (delta * diff[:, None]))
            for idx, pos in pins:
                x[idx] = pos
            np.maximum(x[:, 2], 0.7678, out=x[:, 2])
        self.points = self.skin @ x
        self.points[:, 2] += 0.018 * self.local[:, 2]

    def geometry(self):
        p = self.points
        f = self.faces
        tri = p[f]
        face = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        normals = np.column_stack(
            [np.bincount(f.ravel(), np.repeat(a, 3), minlength=len(p)) for a in face.T]
        )
        normals /= np.maximum(1e-10, np.linalg.norm(normals, axis=1, keepdims=True))
        return p, normals, np.vstack((f, f[:, ::-1]))


class Liquid:
    """Reduced particle stream with a reservoir, ballistic flight and moving cups."""

    count = 120

    def __init__(self, o, records):
        self.bottle = o["relative_plane"]
        self.cups = [
            c
            for c in records
            if c["category"] in ("mug", "wine_bowl", "cup") and c.get("type") != "cluttered"
        ]
        self.points = np.tile(o["default_pos"], (self.count, 1))
        self.v = np.zeros_like(self.points)
        self.mode = np.full(self.count, -1, dtype=int)
        rng = np.random.default_rng(int(o["category_idx"]))
        self.offset = rng.uniform(-0.012, 0.012, (self.count, 3))
        self.fraction = 0.0

    def advance(self, s):
        pos, r = world(s, self.bottle)
        axis = r.apply([0, 0, 1])
        held = self.mode == -1
        self.points[held] = pos + r.apply(self.offset[held])
        # The outlet follows the real bottle neck. No object gets credit until
        # the free stream crosses the rim and the upstream geometry checks pass.
        if axis[2] < 0.04:
            self.fraction += 0.35 + 1.6 * max(0.0, -axis[2])
            k = int(self.fraction)
            self.fraction -= k
            leave = np.flatnonzero(held)[:k]
            self.mode[leave] = 0
            self.points[leave] = pos + 0.158 * axis + 0.24 * self.offset[leave]
            self.v[leave] = 0.24 * axis + 2 * self.offset[leave]
        flying = self.mode == 0
        self.v[flying, 2] -= 0.0981
        old = self.points.copy()
        self.points[flying] += 0.01 * self.v[flying]
        for i, c in enumerate(self.cups, 1):
            place, q = world(s, c["label"])
            lo, hi = np.asarray(c["model"]["parts"]["base"]["bounds"])
            radius = (hi[1] - lo[1]) / 2 - 0.003
            center = np.array([0.0, 0.0, (lo[2] + hi[2]) / 2])
            if c["category"] == "mug":
                center[0] = np.sign((lo[0] + hi[0])) * (hi[0] - lo[0] - 2 * radius) / 2
            above = q.inv().apply(old - place)
            now = q.inv().apply(self.points - place)
            capture = (
                flying
                & (above[:, 2] >= hi[2])
                & (now[:, 2] < hi[2])
                & (np.linalg.norm(now[:, :2] - center[:2], axis=1) < radius)
            )
            self.mode[capture] = i
            filled = self.mode == i
            self.points[filled] = place + q.apply(center + self.offset[filled])
            if q.apply([0, 0, 1])[2] < 0.25:
                self.mode[filled] = 0
                self.v[filled] = 0
        hit = flying & (self.points[:, 2] < 0.768)
        self.mode[hit] = -2
        self.points[hit, 2] = 0.768

    def geometry(self):
        p = self.points
        normals = np.concatenate((np.eye(3), -np.eye(3)))
        face = np.array(
            [[2, 0, 1], [2, 1, 3], [2, 3, 4], [2, 4, 0], [5, 1, 0], [5, 3, 1], [5, 4, 3], [5, 0, 4]]
        )
        return (
            (p[:, None, :] + normals * 0.0036).reshape(-1, 3),
            np.tile(normals, (len(p), 1)),
            (face + 6 * np.arange(len(p))[:, None, None]).reshape(-1, 3),
        )


class Special:
    def __init__(self, s):
        self.cloth = None
        self.fluids = {}
        self.belt = None
        for o in s.records:
            if o["kind"] == "Garment":
                self.cloth = Cloth(o)
            if o["kind"] == "Fluid":
                self.fluids[o["label"]] = Liquid(o, s.records)
            if o["kind"] == "Dynamic":
                self.belt = s.model.get_joint("belt_axis")
                # Both conveyor USDs author physxSurfaceVelocity = (-.1,0,0).
                # Layouts rotate the belt 180 degrees. Use the physical surface
                # value, not the separate graph variable for texture animation.
                self.speed = 0.1
        self.flex = [self.cloth] if self.cloth else list(self.fluids.values())

    def advance(self, s):
        if self.belt is not None:
            # A translating collision surface transmits friction to the load.
            if self.belt.get_dof_pos(s.data)[0] > 0.03:
                self.belt.set_dof_pos(s.data, np.zeros(1, np.float32))
            self.belt.set_dof_vel(s.data, np.array([self.speed], np.float32))
        for obj in self.flex:
            obj.advance(s)

    def configure(self, app):
        if self.flex:
            p, n, f = self.geometry()
            app._configure_deformable_geometry(
                mx.render.DeformableGeometryLayout(p.size // 3, f.size, 1)
            )
        else:
            app._configure_deformable_geometry(None)

    def geometry(self):
        points, normals, indices = [], [], []
        offset = 0
        for obj in self.flex:
            p, n, f = obj.geometry()
            points.append(p)
            normals.append(n)
            indices.append(f + offset)
            offset += len(p)
        return (
            np.concatenate(points).astype("f").ravel(),
            np.concatenate(normals).astype("f").ravel(),
            np.concatenate(indices).astype("uint32").ravel(),
        )

    def render(self, app):
        if self.flex:
            p, n, f = self.geometry()
            app._queue_deformable_geometry(
                mx.render.DeformableGeometryFrame(p, n, f, [mx.render.DeformableGeometryDraw(0, f.size)])
            )
