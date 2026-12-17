"""Extract only the numeric Franka commands and sorting order from pinned upstream assets."""

import json
import pickle
from pathlib import Path
import numpy as np
from numpy._core.numeric import _frombuffer


class ArraysOnly(pickle.Unpickler):
    def find_class(self, module, name):
        if name == "_frombuffer" and module in ("numpy.core.numeric", "numpy._core.numeric"):
            return _frombuffer
        if (module, name) == ("numpy", "dtype"):
            return np.dtype
        raise ValueError((module, name))


def discard_path(arm):
    """Shift the Panda approach behind the tile to account for the local fingertip boxes."""
    from xml.etree import ElementTree as ET
    from scipy.spatial.transform import Rotation

    joints = list(ET.parse("assets/franka/panda.urdf").iter("joint"))[:9]
    frames = [
        (
            np.fromstring(j.find("origin").get("xyz"), sep=" "),
            Rotation.from_euler(
                "xyz", np.fromstring(j.find("origin").get("rpy", "0 0 0"), sep=" ")
            ).as_matrix(),
        )
        for j in joints
    ]

    def fk(q):
        p = np.array([0.0, 0.6, 0.765])
        r = Rotation.from_euler("z", -90, degrees=True).as_matrix()
        origins, axes = [], []
        turns = Rotation.from_rotvec(np.c_[np.zeros((7, 2)), q]).as_matrix()
        for k, (xyz, rot) in enumerate(frames):
            p = p + r @ xyz
            r = r @ rot
            if k < 7:
                origins.append(p)
                axes.append(r[:, 2])
                r = r @ turns[k]
        p += r[:, 2] * 0.102
        return p, np.column_stack([np.cross(axes, p - origins), axes]).T

    out = arm.copy()
    for i in range(int(0.30 * len(arm)), int(0.80 * len(arm))):
        u = i / len(arm)
        q = arm[i].astype(float)
        p, _ = fk(q)
        goal = p.copy()
        k = np.interp(u, [0.30, 0.37, 0.72, 0.80], [0, 1, 1, 0])
        goal[1] += k * (
            np.interp(u, [0.37, 0.47, 0.60, 0.665, 0.72], [0.089, 0.089, 0.008, 0.008, 0.069]) - p[1]
        )
        goal[2] += k * (
            np.interp(u, [0.37, 0.47, 0.60, 0.665, 0.72], [0.849, 0.818, 0.811, 0.856, 0.863]) - p[2]
        )
        for _ in range(4):
            tcp, j = fk(q)
            q += np.linalg.pinv(j) @ np.r_[goal - tcp, 0.0, 0.0, 0.0]
        out[i] = q
    return out


def main():
    root = Path(".assets/Assets/Traj/RoboDojo")
    folder = Path("assets/support")
    folder.mkdir(exist_ok=True)
    for p in sorted(root.rglob("*.pkl")):
        with p.open("rb") as f:
            a = ArraysOnly(f).load()
        items = [i for chunk in a["joint_path"] for i in chunk]
        arm = np.array([i["support_arm0_joint_state"]["position"] for i in items], np.float32).reshape(
            len(items), -1
        )
        fingers = np.array(
            [i["support_ee0_joint_state"]["position"] for i in items], np.float32
        ).reshape(len(items), -1)
        file = folder / (p.relative_to(root).parts[0] + "_" + p.stem)
        print(file, arm.shape, fingers.shape, arm[0].round(2), fingers.min(), fingers.max())
        if "make_kong" in str(p):
            np.savez_compressed(file, arm=discard_path(arm), fingers=fingers, raw=arm)
        else:
            np.savez_compressed(file, arm=arm, fingers=fingers)
        if "target_label" in a:
            file.with_suffix(".json").write_text(
                json.dumps({k: a[k] for k in ["target_label", "aim_label", "target_place_tag"]})
            )


if __name__ == "__main__":
    main()
