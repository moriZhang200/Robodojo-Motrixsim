"""Compare the local rule definitions with an unmodified RoboDojo source tree."""

import argparse
import ast
import hashlib
import json
from pathlib import Path
import re

from catalog import TASKS, DUELS

HERE = Path(__file__).resolve().parent
CONFIG = HERE / ".assets" / "rules-source"
REFERENCE = Path(CONFIG.read_text().strip()) if CONFIG.exists() else None
LOCAL = HERE / "dojo_rules"


def definitions(source):
    tree = ast.parse(source)
    return {
        f"{c.name}.{method.name}": ast.dump(method)
        for c in tree.body
        if isinstance(c, ast.ClassDef)
        for method in c.body
        if isinstance(method, ast.FunctionDef)
    }


def check(reference):
    tasks = reference / "task/RoboDojo/tasks"
    upstream = {p.stem for p in tasks.glob("*.py") if p.stem != "__init__"}
    if upstream != set(TASKS):
        raise ValueError(f"Task inventory differs: {upstream.symmetric_difference(TASKS)}")
    matched = {}
    for task in TASKS:
        source = (tasks / (task + ".py")).read_text()
        original = definitions(source)
        current = definitions((LOCAL / "tasks" / (task + ".py")).read_text())
        if task in DUELS:
            original = {k: v for k, v in original.items() if not k.endswith(".load_support_arm_traj")}
        if original != current:
            raise ValueError(f"Task method mismatch in {task}")
        matched[task] = dict(
            sha256=hashlib.sha256(source.encode()).hexdigest(),
            methods=len(current),
            process_score=any(k.endswith(".get_score") for k in current),
        )
    for module in ("func_parser", "reward_manager"):
        code = (reference / f"env/reward_manager/{module}.py").read_text()
        code = (
            code.replace("import torch\n", "")
            .replace("from utils.transformer", "from dojo_rules.transformer")
            .replace("from env.reward_manager.func_parser", "from dojo_rules.func_parser")
        )
        code = re.sub(r"isinstance\((\w+), torch.Tensor\)", r'hasattr(\1, "detach")', code)
        if ast.dump(ast.parse(code)) != ast.dump(ast.parse((LOCAL / (module + ".py")).read_text())):
            raise ValueError(f"Rule engine mismatch in {module}")
    if (reference / "utils/transformer.py").read_bytes() != (LOCAL / "transformer.py").read_bytes():
        raise ValueError("Coordinate helpers differ")
    return dict(
        task_count=len(matched),
        process_score_count=sum(v["process_score"] for v in matched.values()),
        support_loaders_replaced=list(DUELS),
        tasks=matched,
    )


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument(
        "source",
        type=Path,
        nargs="?" if REFERENCE else None,
        default=REFERENCE,
        help="Original RoboDojo source directory",
    )
    print(json.dumps(check(arg.parse_args().source), indent=2))
