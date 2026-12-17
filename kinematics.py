"""Position and attitude control about the center of the X5 finger pads."""

import numpy as np
from scipy.spatial.transform import Rotation as Rot

from scene import BASE_ROT, BASES, JOINTS, TCP

LIMITS = np.array([j[-1] for j in JOINTS[:6]]).T
ORIGINS = [(p, r.as_matrix(), axis) for _, _, p, r, axis, _ in JOINTS[:6]]
AXES = np.array([axis for _, _, axis in ORIGINS])


def forward(side, q):
    """Return world TCP position, orientation matrix, and its geometric Jacobian."""
    frames = Rot.from_rotvec(AXES * q[:, None]).as_matrix()
    p, r = BASES[side], BASE_ROT.as_matrix()
    origins, axes = [], []
    for (offset, fixed, axis), move in zip(ORIGINS, frames, strict=True):
        p = p + r @ offset
        r = r @ fixed
        origins.append(p)
        axes.append(r @ axis)
        r = r @ move
    tcp = p + r @ TCP
    return tcp, r, np.column_stack((np.cross(axes, tcp - origins), axes)).T


def solve(side, q0, p_goal, r_goal, iterations=7):
    q = q0.astype(float)
    for _ in range(iterations):
        p, r, jac = forward(side, q)
        w = Rot.from_matrix(r_goal @ r.T).as_rotvec()
        if np.linalg.norm(p_goal - p) < 2e-6 and np.linalg.norm(w) < 1e-5:
            return q
        jac[3:] *= 0.18
        err = np.concatenate((p_goal - p, w * 0.18))
        dq = np.linalg.solve(jac.T @ jac + np.eye(6) * 1e-6, jac.T @ err)
        q = np.clip(q + dq / max(1, np.max(np.abs(dq)) / 0.18), *LIMITS)
    return None


def down(degrees=90):
    return (BASE_ROT * Rot.from_euler("y", degrees, degrees=True)).as_matrix()
