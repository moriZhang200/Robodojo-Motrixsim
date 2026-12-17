"""Single-scene adapter for the upstream RoboDojo reward code, units m and wxyz."""

from copy import copy, deepcopy
from importlib import import_module
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.spatial.transform import Rotation
from dojo_rules.transformer import pose_to_matrix, matrix_to_pose

SUPPORT = Path(__file__).resolve().parents[1] / "assets/support"


class Instance:
    def __init__(self, manager, spec):
        self.manager = manager
        self.spec = spec
        self.name = spec["label"]
        self.init_pos = np.array(spec["default_pos"])
        self.init_ori = np.array(spec["default_ori"])
        self.meta = spec["metadata"]
        self.model = spec["model"]

    def get_all_joints_info(self):
        return {v["name"]: self.get_joint_info(v["name"]) for v in self.model["joints"].values()}

    def get_joint_info(self, joint):
        j = next(v for v in self.model["joints"].values() if v["name"] == joint)
        idx = self.manager.joints[self.name + "__" + joint]
        return dict(
            index=idx,
            position=float(self.manager.q[idx]) + j["start"],
            lower=j["limits"][0],
            upper=j["limits"][1],
        )

    def get_link_pose(self, link):
        label = self.name + "__" + link
        p = self.manager.poses.get(label, self.manager.poses[self.name])
        matrix = pose_to_matrix(p)
        if link in self.model["links"]:
            matrix = matrix @ self.model["links"][link]
        return matrix_to_pose(matrix)

    def sample_mesh_vertices(self):
        cloth = self.manager.sim.special.cloth
        return cloth.points, cloth.local, self.init_pos, self.init_ori

    def get_particle_positions(self):
        # The reference predicate expects positions in the original fluid frame.
        p = self.manager.sim.special.fluids[self.name].points
        r = Rotation.from_quat(self.init_ori, scalar_first=True)
        return [r.inv().apply(p - self.init_pos)]


class Layout:
    def __init__(self, s):
        self.sim = s
        self.records = s.records
        self.objs = {o["label"]: Instance(self, o) for o in self.records}
        self.instance_type_by_env = [{o["label"]: o["kind"].lower() for o in self.records}]
        self.joints = dict(zip(s.model.joint_names, s.model.joint_dof_pos_indices, strict=True))
        self.links = {
            n: i
            for i, n in enumerate(s.model.link_names)
            if n in self.objs or "__" in n or n.endswith("_link6") or n == "panda_hand"
        }
        self.static = {
            o["label"]: np.array(o["default_pos"] + o["default_ori"], float) for o in self.records
        }
        self.refresh()

    def refresh(self):
        self.q = self.sim.data.dof_pos
        self.poses = self.static.copy()
        names = list(self.links)
        x = self.sim.model.get_link_poses(self.sim.data, list(self.links.values()))
        self.poses.update(zip(names, x[:, [0, 1, 2, 6, 3, 4, 5]].astype(float), strict=True))
        self.frames = {}

    def get_layout_records(self, env_idx, type):
        return [s for s in self.records if s["kind"] == type]

    def get_instance_name(self, env_idx=0, label=None):
        return label if label in self.objs else None

    def get_labels_by_prefix(self, prefix, env_idx):
        return [k for k in self.objs if k.startswith(prefix)]

    def get_scene_object(self, env_idx=0, inst_name=None):
        return self.objs.get(inst_name)

    def get_instance_pose(self, env_idx=0, label=None, inst_name=None, relative=True):
        v = self.poses.get(inst_name or label)
        return (v[:3], v[3:]) if v is not None else (None, None)

    def get_instance_metadata(self, env_idx=0, inst_name=None, label=None):
        item = self.objs.get(inst_name or label)
        return item.meta if item else None

    def get_instance_bbox_vertices(self, inst_name, env_idx):
        geom = self.objs[inst_name].meta["geometry"]
        return np.array((geom.get("oriented_bbox") or geom["aligned_bbox"])["vertices"], float)

    def _frame(self, name, base):
        if (name, base) not in self.frames:
            p = self.objs[name].get_link_pose(base) if base else self.poses[name]
            self.frames[name, base] = pose_to_matrix(p)
        return self.frames[name, base]

    def get_functional_points(self, tag, type, config, ret="list", obj_name=None, env_idx=0):
        item = config.get(type, {}).get("functional", {}).get(tag, {})
        mat = self._frame(obj_name, item.get("base_link"))
        out = [mat @ pose_to_matrix(f) for f in item.get("frame", [])]
        return out if ret == "matrix" else [list(matrix_to_pose(m)) for m in out]

    def get_support_points(self, tag, type, config, ret="list", obj_name=None, env_idx=0):
        item = config.get(type, {}).get("support", {}).get(tag, {})
        mat = self._frame(obj_name, item.get("base_link"))
        out = [mat @ pose_to_matrix(f) for f in item.get("center", [])]
        return (out if ret == "matrix" else [list(matrix_to_pose(m)) for m in out]), item.get(
            "radius", []
        )


class Robots:
    def __init__(self, layout, support):
        self.layout = layout
        self.robot_list = [
            SimpleNamespace(
                arm_name=n + "_arm",
                index=i,
                type="target",
                gripper_scale=(-0.01, 0.044),
                link=n + "_link6",
            )
            for i, n in enumerate(["left", "right"])
        ]
        if support:
            self.robot_list.append(
                SimpleNamespace(arm_name="support_arm0", type="support", link="panda_hand")
            )

    def get_real_endpose(self, robot):
        return [self.layout.poses[robot.link]]

    def get_robot_by_arm_name(self, arm_tag):
        return next((x for x in self.robot_list if x.arm_name == arm_tag), None)

    def get_end_effector_real_val(self, robot, env_idx_list=None):
        return [self.layout.q[8 * robot.index + 6 : 8 * robot.index + 8]]

    def plan_ee(self, result, **kwargs):
        return [{"q": v} for v in result["position"]]

    def plan_endeffector_joint(self, result, **kwargs):
        return [{"grip": v} for v in result["position"]]


class TaskEnv:
    """The small part of the Isaac task environment needed by evaluation."""

    def __init__(self, config, app, **kwargs):
        self.session = config
        self.num_envs = 1
        self.success = [True]
        self.eval_seed = 0
        self.unstable = False
        self.layout = Layout(config)
        self.scene_manager = SimpleNamespace(layout_manager=self.layout, env_origins=np.zeros((1, 3)))
        self.robot_manager = Robots(self.layout, config.has_support)

    def get_env_seed(self, env_idx):
        return self.session.number

    def _set_env_seed(self, env_idx):
        np.random.seed(self.get_env_seed(env_idx))

    def mark_env_unstable(self, env_idx):
        self.unstable = True

    def load_support_arm_traj(self):
        # Offline extraction avoids loading or executing pickled data at runtime.
        task = self.session.task

        def load(suffix):
            with np.load(SUPPORT / f"{task}_{suffix}.npz", allow_pickle=False) as f:
                return {k: {"position": f[name]} for k, name in [("arm", "arm"), ("eef", "fingers")]}

        if task == "play_tic_tac_toe":
            self.traj = [[load(f"{i}_{j}") for j in range(9)] for i in range(4)]
            return
        if task == "make_kong":
            self.push, self.kong, self.push_idx = self.process_execution_order()
            number = self.push_idx[0]
        else:
            number = self.session.number
            meta = json.loads((SUPPORT / f"{task}_{number}.json").read_text())
            for key, vals in meta.items():
                setattr(self, key, [[v] for v in vals])
        self.traj = {k: [v] for k, v in load(number).items()}


class Judge:
    def __init__(self, session):
        cls = getattr(import_module("dojo_rules.tasks." + session.task), session.task)
        e = self.env = cls(session, None)
        m = self.manager = e.reward_manager
        m.initialize(e)
        m.init_state()
        e.run_reward()
        self.graded = hasattr(e, "get_score")
        if self.graded:
            e.get_score()
        self.instruction = e.gen_instruction(0)[0]
        for spec in session.records:
            token = "<" + spec["label"] + ">"
            if token in self.instruction:
                source = spec["folder"] / "description.json"
                desc = (
                    json.loads(source.read_text())["description"]
                    if source.is_file()
                    else spec["category"]
                )
                self.instruction = self.instruction.replace(
                    token, desc if isinstance(desc, str) else desc[0]
                )
        self.total = len(m.check_list[0]) + len(m.trigger_check_list[0])
        self.steps = 0
        self.score = 0
        self.passed = False
        self.queries = []
        self.remaining = self.total
        if session.has_support:
            e.query_support_arm_traj(0)

    def preview(self, final=True):
        # A live preview must not consume any terminal checks or process scores.
        m = self.manager
        if final and (m.final_check_list[0] or m.final_score_list[0]):
            m = copy(m)
            for name in (
                "final_check_list",
                "final_score_list",
                "final_score_achieved",
                "final_score_completed_count",
            ):
                v = getattr(m, name)
                setattr(m, name, [list(v[0])] if isinstance(v[0], list) else v.copy())
            m.func_parser = copy(m.func_parser)
            m.func_parser.pre_state = deepcopy(m.func_parser.pre_state)
            m.func_parser.joint_ratio_transition_state = deepcopy(
                m.func_parser.joint_ratio_transition_state
            )
        rewards = m.get_reward(final_check=final)
        self.passed = bool(rewards[0]) and not self.env.unstable
        # eval_env awards a full point on success, even on tasks whose last
        # partial milestone is below 100 (e.g. inserting both slices of toast).
        partial = float(m.get_score(rewards)[0]) if self.graded else 0.0
        self.score = 100.0 if self.passed else 0.0 if self.env.unstable else partial
        self.remaining = len(m.check_list[0]) + len(m.trigger_check_list[0])
        self.queries = [(int(q[-1]), int(q[-2])) for q in [*m.query_list[0], *m.trigger_query_list[0]]]

    def step(self):
        self.env.layout.refresh()
        self.manager.step()
        self.steps += 1
        if self.env.session.has_support:
            self.env.query_support_arm_traj(0)
            self.env.check_support_arm_stable(0)
        # The upstream evaluator enables terminal predicates at timeout or on failure.
        # Practice mode also displays the result of ending the episode right now.
        final = not self.env.session.timed or self.steps >= self.env.step_lim or not self.env.success[0]
        self.preview(final=final)
