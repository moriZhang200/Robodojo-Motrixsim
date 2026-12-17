"""Keyboard EEF teleoperation, local MotrixSim only."""

import argparse
import json
import time
from datetime import datetime

import motrixsim as mx

from console_view import Console, Feeds, pg
from scene import ROOT
from simulator import FINGER_MIN, OPEN, TASKS, TICK, Session


def axes(keys):
    def axis(a, b):
        return int(a in keys) - int(b in keys)

    return (
        (axis(pg.K_d, pg.K_a), axis(pg.K_w, pg.K_s), axis(pg.K_e, pg.K_q)),
        (axis(pg.K_u, pg.K_o), axis(pg.K_i, pg.K_k), axis(pg.K_j, pg.K_l)),
        axis(pg.K_g, pg.K_f),
        bool({pg.K_LSHIFT, pg.K_RSHIFT} & keys),
    )


class Driver:
    def __init__(self, ui, app, args):
        self.ui, self.app, self.args = ui, app, args
        self.keys = set()
        self.taps = set()
        self.paused = False
        self.focus = True
        self.notice = ""
        self.until = 0.0
        self.pending = False
        self.menu_index = None
        self.details = False
        self.timed = getattr(args, "timed", False)
        self.ui.fast = args.fast
        self.load(args.task, args.layout)
        if getattr(args, "menu", False) and not args.check:
            self.key(pg.K_m)

    def load(self, task, number):
        self.ui.loading(task)
        self.session = Session(task, number)
        self.session.timed = self.timed
        self.menu_index = None
        self.details = False
        self.feeds = Feeds(self.app, self.session, self.args.fast)
        self.frames = self.feeds.read(self.session.data)
        self.keys.clear()
        self.taps.clear()
        self.paused = False
        self.ui.primary = 0
        self.ui.fps = 0
        self.notice = ""
        self.pending = True
        self.reset_clock = True

    def tell(self, msg):
        self.notice = msg
        self.until = time.monotonic() + 2.5

    def submit(self):
        """Record a local attempt. No upload, external client or official rank."""
        s = self.session
        folder = ROOT / "results" / "attempts"
        folder.mkdir(parents=True, exist_ok=True)
        name = datetime.now().strftime("%Y%m%d-%H%M%S-%f") + "_" + s.task + "_" + str(s.number)
        report = {
            "local_practice": True,
            "backend": "motrixsim",
            "task": s.task,
            "seed": 0,
            "layout_index": s.number,
            "passed": s.solved,
            "score": s.judge.score,
            "instruction": s.judge.instruction,
            "timed": s.timed,
            "step_limit": s.judge.env.step_lim,
            "checks": s.judge.steps,
            "remaining_stages": s.judge.remaining,
            "violated": not bool(s.judge.env.success[0]),
            "unstable": s.judge.env.unstable,
            "event_counts": s.judge.queries,
            "arms_home": s.home,
            "object_conditions": bool(s.placed),
            "status": s.status,
            "simulation_seconds": round(s.elapsed, 2),
        }
        (folder / (name + ".json")).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        pg.image.save(self.ui.img, str(folder / (name + ".png")))
        self.tell(("通过" if s.solved else "未通过") + " · 本地结果已保存")

    def key(self, k):
        s = self.session
        if self.menu_index is not None:
            arrows = {
                pg.K_LEFT: -1,
                pg.K_RIGHT: 1,
                pg.K_UP: -3,
                pg.K_DOWN: 3,
                pg.K_a: -9,
                pg.K_d: 9,
                pg.K_PAGEUP: -9,
                pg.K_PAGEDOWN: 9,
            }
            if k in arrows:
                self.menu_index = (self.menu_index + arrows[k]) % len(TASKS)
            elif k in (pg.K_LEFTBRACKET, pg.K_RIGHTBRACKET):
                self.menu_layout = (self.menu_layout + (1 if k == pg.K_RIGHTBRACKET else -1)) % 3
            elif k in (pg.K_m, pg.K_ESCAPE):
                self.menu_index = None
                self.reset_clock = True
            elif k == pg.K_RETURN or isinstance(k, tuple):
                index = self.menu_index if k == pg.K_RETURN else k[1]
                self.load(TASKS[index], self.menu_layout)
            return
        if k == pg.K_m:
            self.menu_index = TASKS.index(s.task)
            self.menu_layout = s.number
            self.keys.clear()
            self.taps.clear()
            self.details = False
            self.done = set()
            for path in (ROOT / "results/attempts").glob("*.json"):
                try:
                    info = json.loads(path.read_text())
                    if info["passed"] and info["task"] in TASKS:
                        self.done.add((info["task"], info["layout_index"]))
                except (KeyError, ValueError, OSError):
                    continue
            return
        if k == pg.K_b or (self.details and k == pg.K_ESCAPE):
            self.details = not self.details
            self.keys.clear()
            self.taps.clear()
            self.reset_clock = True
            return
        if self.details and k != pg.K_RETURN:
            return
        if k in (pg.K_1, pg.K_2, pg.K_TAB):
            s.active = 1 - s.active if k == pg.K_TAB else int(k == pg.K_2)
            self.keys.clear()
            self.taps.clear()
            s.halt()
        elif k == pg.K_v:
            self.ui.primary = (self.ui.primary + 1) % 3
        elif k == pg.K_c:
            self.ui.guides = not self.ui.guides
        elif k == pg.K_z:
            # Only relaunch camera rendering, never reset the running world.
            self.keys.clear()
            self.taps.clear()
            self.args.fast = self.ui.fast = not self.args.fast
            self.feeds = Feeds(self.app, s, self.args.fast)
            self.pending = self.reset_clock = True
            self.ui.fps = 0
            self.tell("流畅模式 · 关闭阴影" if self.args.fast else "画质模式 · 开启阴影")
        elif k == pg.K_n:
            self.load(TASKS[(TASKS.index(s.task) + 1) % len(TASKS)], 0)
        elif k in (pg.K_LEFTBRACKET, pg.K_RIGHTBRACKET):
            self.load(s.task, (s.number + (1 if k == pg.K_RIGHTBRACKET else -1)) % 3)
        elif k == pg.K_r:
            s.reset()
            self.keys.clear()
            self.taps.clear()
            self.paused = False
            self.pending = True
            self.reset_clock = True
            self.tell("场景已重置")
        elif k == pg.K_p:
            self.keys.clear()
            self.taps.clear()
            self.paused = not self.paused
        elif k == pg.K_RETURN:
            self.submit()
        elif not self.paused:
            if k in (pg.K_t, pg.K_h):
                self.keys.clear()
                self.taps.clear()
                s.preset(home=k == pg.K_h)
            elif k == pg.K_SPACE:
                s.grip[s.active] = FINGER_MIN if s.grip[s.active] > OPEN / 2 else OPEN
            else:
                self.keys.add(k)
                self.taps.add(k)

    def events(self):
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return False
            if event.type == pg.WINDOWFOCUSLOST:
                self.focus = False
                self.keys.clear()
                self.taps.clear()
            elif event.type == pg.WINDOWFOCUSGAINED:
                self.focus = True
                self.keys.clear()
                self.taps.clear()
                self.reset_clock = True
            elif event.type == pg.KEYDOWN and not getattr(event, "repeat", False):
                if event.key == pg.K_ESCAPE and self.menu_index is None and not self.details:
                    return False
                if event.key in (pg.K_LGUI, pg.K_RGUI, pg.K_LALT, pg.K_RALT, pg.K_LCTRL, pg.K_RCTRL):
                    self.keys.clear()
                    self.taps.clear()
                elif not (getattr(event, "mod", 0) & (pg.KMOD_GUI | pg.KMOD_ALT | pg.KMOD_CTRL)):
                    self.key(event.key)
            elif event.type == pg.KEYUP:
                self.keys.discard(event.key)
            elif event.type == pg.MOUSEWHEEL and self.menu_index is not None and event.y:
                self.key(pg.K_a if event.y > 0 else pg.K_d)
            elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
                if self.details:
                    self.key(pg.K_b)
                    continue
                k = self.ui.clicked(event.pos)
                if k is not None:
                    self.key(k)
        return True

    def check_gallery(self):
        """Exercise the native gallery and live camera switches for --check."""
        out = ROOT / "results"
        out.mkdir(exist_ok=True)
        self.key(pg.K_m)
        self.menu_index = 0
        self.menu_layout = 0
        for i in range((len(TASKS) + 8) // 9):
            self.ui.menu(self.menu_index, self.menu_layout, self.done)
            pg.image.save(self.ui.img, str(out / f"menu{i + 1}.png"))
            self.key(pg.K_d)
        for task in (
            "press_by_number",
            "pick_from_conveyor_by_image",
            "fold_clothes",
            "pour_by_language",
            "play_tic_tac_toe",
            "stack_blocks_random",
            "make_toast",
        ):
            if self.menu_index is None:
                self.key(pg.K_m)
            self.key(("select", TASKS.index(task)))
            for _ in range(8):
                self.session.tick()
            frames = self.feeds.read(self.session.data)
            self.ui.draw(self.session, frames, False, False, "")
            pg.image.save(self.ui.img, str(out / (task + ".png")))
            if task == "pour_by_language":
                self.key(pg.K_b)
                self.ui.draw(self.session, frames, False, False, "", details=self.details)
                pg.image.save(self.ui.img, str(out / "task-details.png"))
                self.key(pg.K_b)
        print("Gallery and camera checks passed", flush=True)

    def loop(self):
        clock = pg.time.Clock()
        accum = 0.0
        prev = time.monotonic()
        start = prev
        i = 0
        testing = self.args.check
        while self.events():
            if testing:
                self.focus = True
                if i in (2, 58):
                    self.key(pg.K_t)
                if i == 53:
                    self.key(pg.K_TAB)
                if i in (84, 163):
                    self.key(pg.K_z)
                if i == 100:
                    self.key(pg.K_w)
                if i == 112:
                    self.keys.clear()
                if i == 119:
                    self.key(pg.K_SPACE)
                if i == 146:
                    self.key(pg.K_v)
                if i == 153:
                    self.key(pg.K_v)
                if i == 160:
                    self.key(pg.K_v)
                if i in (166, 174):
                    self.key(pg.K_n)
                if i == 182:
                    self.key(pg.K_RIGHTBRACKET)
            now = time.monotonic()
            dt = min(0.09, now - prev)
            prev = now
            if self.reset_clock:
                accum = dt = 0.0
                self.reset_clock = False
            if self.menu_index is not None:
                if i == 0:
                    print(f"Ready: {len(TASKS)} tasks, 3 layouts each", flush=True)
                    i += 1
                self.ui.menu(self.menu_index, self.menu_layout, self.done)
                clock.tick(24)
                continue
            paused = self.paused or not self.focus
            if not paused and not self.details and not self.session.expired:
                accum += dt
                while accum + 1e-10 >= TICK:
                    # Short taps between two camera frames still move one tick.
                    self.session.tick(*axes(self.keys | self.taps))
                    self.taps.clear()
                    accum -= TICK
                self.pending = True
            if self.pending:
                self.frames = self.feeds.read(self.session.data)
                self.pending = False
            notice = self.notice if now < self.until else ""
            self.ui.draw(
                self.session,
                self.frames,
                paused,
                axes(self.keys)[3],
                notice,
                self.focus,
                self.timed,
                self.details,
            )
            if i == 0 and not testing:
                print(f"Ready: {self.session.task} / {self.session.number}, 3 cameras", flush=True)
            clock.tick(60 if not paused else 8)
            if i % 10 == 0 and not paused:
                self.ui.fps = clock.get_fps()
            if testing:
                if i in (1, 50, 125, 150, 170, 178, 186):
                    out = ROOT / "results"
                    out.mkdir(exist_ok=True)
                    pg.image.save(self.ui.img, str(out / f"console_{i}.png"))
                    p, _ = self.session.tcp(self.session.active)
                    print(
                        json.dumps(
                            {
                                "frame": i,
                                "task": self.session.task,
                                "arm": self.session.active,
                                "tcp": p.tolist(),
                                "fast": self.args.fast,
                                "fps": round(self.ui.fps, 1),
                                "sec": round(now - start, 2),
                            }
                        ),
                        flush=True,
                    )
                if i >= 186:
                    self.check_gallery()
                    break
            i += 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", choices=TASKS, default=TASKS[0])
    parser.add_argument("--layout", type=int, choices=range(3), default=0)
    parser.add_argument("--menu", action="store_true", help="Open the task gallery at startup")
    parser.add_argument(
        "--timed", action="store_true", help="Stop at the upstream task step limit at 25 Hz"
    )
    parser.add_argument("--fast", action="store_true", help="Render without shadows")
    parser.add_argument(
        "--check", action="store_true", help="Exercise the local desktop UI for a few seconds and exit"
    )
    args = parser.parse_args()
    mx.init_thread_pool(2)
    ui = Console()
    ui.loading(args.task)
    try:
        with mx.render.RenderApp(headless=True, log_level="ERROR") as app:
            Driver(ui, app, args).loop()
    finally:
        pg.quit()


if __name__ == "__main__":
    main()
