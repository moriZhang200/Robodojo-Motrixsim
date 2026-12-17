"""Compile original layouts, check start states, exercise EEF and optional camera readback."""

import argparse
from copy import copy, deepcopy
import json
import time
import traceback
from pathlib import Path

import motrixsim as mx
import numpy as np
from catalog import TASKS, ASSETS
from simulator import Session


def probe_rules(judge):
    """Independently run the registered predicates, including gated later stages.

    Probe a copy so edge detectors and stateful predicates do not see fake steps.
    This checks the interfaces and inputs, not reachability of the goal.
    """
    manager = copy(judge.manager)
    parser = manager.func_parser = copy(manager.func_parser)
    parser.pre_state = deepcopy(parser.pre_state)
    parser.joint_ratio_transition_state = deepcopy(parser.joint_ratio_transition_state)

    def predicates(obj):
        if (
            isinstance(obj, tuple)
            and len(obj) == 2
            and isinstance(obj[0], str)
            and isinstance(obj[1], dict)
        ):
            yield obj
        elif isinstance(obj, (tuple, list, dict)):
            for entry in obj.values() if isinstance(obj, dict) else obj:
                yield from predicates(entry)

    names = []
    for field, items in vars(manager).items():
        if field.endswith("_list") or field == "score_trigger_meta":
            for key, args in predicates(items):
                result = manager.call_func_parser((key, args.copy()), 0)
                assert result is not None and np.isfinite(result), (key, result)
                names.append(key)
    assert names, "No rules registered"
    return sorted(set(names))


def audit(task, number):
    start = time.perf_counter()
    s = Session(task, number)
    q = s.data.dof_pos
    assert np.isfinite(q).all()
    setup = time.perf_counter() - start
    rules = probe_rules(s.judge)
    tick_start = time.perf_counter()
    for _ in range(16):
        s.tick()
    assert np.isfinite(s.data.dof_pos).all()
    assert not s.solved, "Solved at reset"
    assert s.judge.env.success[0], "Failed at reset"
    poses = s.judge.env.layout.poses
    deltas = {
        o["label"]: round(float(np.linalg.norm(poses[o["label"]][:3] - o["default_pos"]) * 1000), 1)
        for o in s.records
        if o["kind"] in ("Rigid", "Articulation") and o.get("type") != "cluttered"
    }
    move = max(deltas.values(), default=0)
    entry = dict(
        task=task,
        layout=number,
        loaded=True,
        setup=round(setup, 2),
        tick_ms=round(1000 * (time.perf_counter() - tick_start) / 16, 2),
        max_drift_mm=move,
        drift={k: v for k, v in deltas.items() if v > 3},
        score=s.judge.score,
        steps=s.judge.total,
        instruction=s.text,
        original=s.judge.instruction,
        rules=rules,
        graded=s.judge.graded,
        limit=s.judge.env.step_lim,
    )
    return s, entry


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("tasks", nargs="*")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--layout", type=int, default=0)
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--file", default="results/audit.jsonl")
    parser.add_argument("--missing", action="store_true")
    args = parser.parse_args()
    failures = []
    mx.init_thread_pool(2)
    Path(args.file).parent.mkdir(parents=True, exist_ok=True)
    app = None
    if args.render:
        from console_view import Feeds, pg

        pg.display.init()
        pg.display.set_mode((10, 10), pg.HIDDEN)
        app = mx.render.RenderApp(headless=True, log_level="ERROR")
        app.__enter__()
    folder = Path("results/scenes")
    if args.render:
        folder.mkdir(parents=True, exist_ok=True)
    try:
        with open(args.file, "w") as f:
            for n in range(3) if args.all else [args.layout]:
                for task in args.tasks or TASKS:
                    if args.missing and (folder / f"{task}_{n}.png").exists():
                        continue
                    print("start", task, n, flush=True)
                    try:
                        s, entry = audit(task, n)
                        if args.render:
                            ui = Feeds(app, s, False)
                            frames = ui.read(s.data)
                            for i, img in enumerate(frames):
                                assert pg.surfarray.array3d(img).std() > 2, (task, n, i)
                            pg.image.save(frames[0], str(folder / f"{task}_{n}.png"))
                            previews = ASSETS / "previews"
                            previews.mkdir(exist_ok=True)
                            pg.image.save(
                                pg.transform.smoothscale(frames[0], (256, 192)),
                                str(previews / f"{task}_{n}.png"),
                            )
                            entry["cameras"] = 3
                            del ui
                        print("done", task, n, entry["max_drift_mm"], entry["tick_ms"], flush=True)
                        del s
                    except Exception as e:
                        failures.append((task, n))
                        entry = dict(task=task, layout=n, loaded=False, error=str(e))
                        traceback.print_exc()
                    print(json.dumps(entry, ensure_ascii=False), file=f, flush=True)
    finally:
        if app is not None:
            app.__exit__(None, None, None)
            pg.quit()
    if failures:
        raise SystemExit(f"Layouts with errors: {failures}")


if __name__ == "__main__":
    main()
