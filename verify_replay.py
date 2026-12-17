"""Optional comparison with a local, read-only RoboDojo Isaac capture."""

import argparse
import json
from pathlib import Path

import motrixsim as mx
import numpy as np

from scene import DT, FINGER_MIN, OPEN, ROOT
from simulator import Session

CONFIG = ROOT / ".assets" / "replay-source"
DEFAULT = Path(CONFIG.read_text().strip()) if CONFIG.exists() else None


def controls(folder):
    chunks = []
    for f in (folder / "recording/motion").glob("*/steps.jsonl"):
        with f.open() as stream:
            for line in stream:
                row = json.loads(line)
                subs = row["actuator_commands"]
                if len(subs) != 10 or not all(
                    c["call_returned"] and all(c["commanded_joint_mask"]) for c in subs
                ):
                    raise ValueError(f"Missing or incomplete controls in {f}")
                chunks.append((row["wall_unix_ns"], [c["commanded_joint_state"] for c in subs]))
    if len(chunks) != 7783:
        raise ValueError("Expected 7783 control steps for this capture")
    raw = np.vstack([row for _, row in sorted(chunks)])
    u = raw[:, [0, 1, 2, 3, 4, 5, 6, 6, 7, 8, 9, 10, 11, 12, 13, 13]].astype("f")
    fingers = [6, 7, 14, 15]
    u[:, fingers] = u[:, fingers] * (OPEN - FINGER_MIN) + FINGER_MIN
    return np.ascontiguousarray(u)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "source",
        type=Path,
        nargs="?" if DEFAULT else None,
        default=DEFAULT,
        help="Directory containing an Isaac capture",
    )
    folder = parser.parse_args().source
    mx.init_thread_pool(2)
    s = Session(layout=json.loads((folder / "initial-layout.json").read_text()))
    actions = controls(folder)
    start = s.positions()
    highest = start[:, 2].copy()
    for i, u in enumerate(actions, 1):
        s.data.actuator_ctrls = u
        for _ in range(round(0.004 / DT)):
            mx.step(s.model, s.data)
        if i % 10 == 0:
            highest = np.maximum(highest, s.positions()[:, 2])
    # Only compare against the final Isaac state after all actions have run.
    entities = json.loads((folder / "final-observation.json").read_text())["oracle"]["entities"]
    ref = {e["label"]: e["pose_world"]["position_m"] for e in entities if e["kind"] == "rigid"}
    final = s.positions()
    error = np.linalg.norm(final - np.array([ref[n] for n in s.names]), axis=1) * 1000.0
    s.evaluate()
    report = {
        "task": s.task,
        "seed": 1101002,
        "control_ticks": len(actions) // 10,
        "actuator_samples": len(actions),
        "motrix_dt_s": DT,
        "max_lifts_mm": ((highest - start[:, 2]) * 1000).round(2).tolist(),
        "block_center_errors_mm": error.round(3).tolist(),
        "arms_home": s.home,
        "stack_predicate": s.aligned,
        "official_evaluation": False,
    }
    print(json.dumps(report, indent=2))
    if not (s.home and s.aligned and np.isfinite(error).all()):
        raise RuntimeError("Final scene is not a stack with arms at home")


if __name__ == "__main__":
    main()
