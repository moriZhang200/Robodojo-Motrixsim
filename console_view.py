"""Native macOS window and three synchronized MotrixSim camera views."""

import os
from functools import lru_cache

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_VIDEO_WINDOW_POS", "center")
import motrixsim as mx
import pygame as pg
from scipy.spatial.transform import Rotation as Rot

from scene import CAMERAS, OPEN
from catalog import ASSETS, TASKS, NAMES
from simulator import TABLE_Z

BG = "#10151b"
PANEL = "#192129"
EDGE = "#33404b"
TEXT = "#f1f5f7"
MUTED = "#a4b2bf"
MINT = "#6ae3c0"
GOLD = "#ffcb79"
BLACK = "#101820"
W, H = 1200, 848
VIEWS = ["头部相机", "左腕相机", "右腕相机"]
RECTS = [pg.Rect(16, 108, 768, 576), pg.Rect(796, 108, 388, 288), pg.Rect(796, 396, 388, 288)]


@lru_cache(64)
def font(size, style):
    return pg.font.Font(
        "/System/Library/Fonts/"
        + {"cn": "STHeiti Medium.ttc", "bold": "Supplemental/Arial Bold.ttf", "mono": "SFNSMono.ttf"}[
            style
        ],
        size,
    )


@lru_cache(512)
def label(string, size, color, style):
    return font(size, style).render(string, True, color)


def icon(size=64):
    img = pg.Surface((size, size), pg.SRCALPHA)
    pg.draw.rect(img, MINT, img.get_rect(), border_radius=size // 4)
    for path in [[(14, 13), (14, 36), (25, 46)], [(50, 13), (50, 36), (39, 46)], [(32, 45), (32, 54)]]:
        pg.draw.lines(
            img,
            BLACK,
            False,
            [(int(x * size / 64), int(y * size / 64)) for x, y in path],
            max(2, size // 12),
        )
    pg.draw.circle(img, BLACK, (size // 2, size * 26 // 64), size // 9)
    return img


class Feeds:
    def __init__(self, app, session, fast=False):
        self.app = app
        self.model = session.model
        self.session = session
        session.special.configure(app)
        config = (
            mx.render.RenderSettings.performance()
            if fast
            else mx.render.RenderSettings(True, True, False, False, False)
        )
        app.launch(self.model, render_settings=config)
        app.opt.set_group_vis(3, False)
        self.indices = [self.model.cameras.get_index(x) for x in CAMERAS]
        self.cams = [app.get_camera(i) for i in self.indices]
        for _ in range(4):
            app.sync(session.data, wait=True)

    def read(self, data):
        self.session.special.render(self.app)
        captures = [cam.capture() for cam in self.cams]
        self.app.sync(data, wait=True)
        frames = []
        for cap in captures:
            img = cap.take_image()
            if img is None:
                raise RuntimeError("Camera capture failed")
            rgba = img.pixels
            h, w, c = rgba.shape
            frames.append(pg.image.frombuffer(rgba, (w, h), "RGBA" if c == 4 else "RGB").convert())
        return frames


@lru_cache(48)
def preview(task, n):
    path = ASSETS / "previews" / f"{task}_{n}.png"
    if not path.is_file():
        return None
    return pg.transform.smoothscale(pg.image.load(str(path)).convert(), (216, 162))


class Console:
    def __init__(self):
        pg.display.init()
        pg.font.init()
        pg.display.set_caption("RoboDojo   ·   ARX X5   /   EEF")
        pg.display.set_icon(icon())
        dw, dh = pg.display.get_desktop_sizes()[0]
        z = min(1.0, (dw - 24) / W, (dh - 96) / H)
        self.screen = pg.display.set_mode((int(W * z), int(H * z)), pg.RESIZABLE)
        self.img = pg.Surface((W, H)).convert()
        self.logo = icon(32)
        self.fast = False
        self.primary = 0
        self.guides = True
        self.fps = 0.0
        self.z = 1.0
        self.offset = (0, 0)
        self.buttons = []

    def text(self, x, y, string, size=16, color=TEXT, style="cn", anchor="midleft"):
        surface = label(string, size, color, style)
        bounds = surface.get_rect(**{anchor: (int(x), int(y))})
        self.img.blit(surface, bounds)
        return bounds

    def box(self, xywh, color, r=6):
        return pg.draw.rect(self.img, color, xywh, border_radius=r)

    def hint(self, x, y, key, caption, lit=False):
        width = max(25, font(14, "bold").size(key)[0] + 14)
        self.box((x, y - 12, width, 24), MINT if lit else "#2b3640", 5)
        self.text(x + width / 2, y, key, 14, BLACK if lit else TEXT, "bold", "center")
        return self.text(x + width + 8, y, caption, 15, MINT if lit else MUTED).right

    def button(self, x, y, width, label_text, key, active=False):
        rect = self.box((x, y, width, 32), MINT if active else "#25323d", 6)
        self.text(x + width / 2, y + 16, label_text, 15, BLACK if active else TEXT, "cn", "center")
        self.buttons.append((rect, key))

    def clicked(self, pos):
        x, y = ((a - b) / self.z for a, b in zip(pos, self.offset, strict=True))
        for box, key in self.buttons:
            if box.collidepoint(x, y):
                return key
        for k, box in enumerate(RECTS):
            if box.collidepoint(x, y):
                self.primary = 0 if k == 0 else self.order()[k]

    def order(self):
        return [self.primary] + [i for i in range(3) if i != self.primary]

    def flip(self):
        width, height = self.screen.get_size()
        self.z = min(width / W, height / H)
        size = (round(W * self.z), round(H * self.z))
        self.offset = ((width - size[0]) // 2, (height - size[1]) // 2)
        self.screen.fill(BG)
        self.screen.blit(
            self.img if size == (W, H) else pg.transform.smoothscale(self.img, size), self.offset
        )
        pg.display.flip()

    def loading(self, task):
        self.img.fill(BG)
        self.img.blit(self.logo, (W // 2 - 16, 350))
        self.text(W // 2, 420, "RoboDojo    /    ARX X5", 26, TEXT, "bold", "center")
        self.text(
            W // 2,
            464,
            "正在加载 " + NAMES[TASKS.index(task)] + " 和三路相机…",
            18,
            MUTED,
            anchor="center",
        )
        self.flip()
        pg.event.pump()

    def fit(self, x, y, txt, width, size=16, color=TEXT):
        while size > 12 and font(size, "cn").size(txt)[0] > width:
            size -= 1
        self.text(x, y, txt, size, color)

    def menu(self, selected, layout, done):
        self.img.fill(BG)
        self.buttons = []
        self.img.blit(self.logo, (18, 18))
        self.text(62, 34, "RoboDojo", 24, TEXT, "bold")
        self.text(202, 34, "选择题目", 22)
        self.text(329, 35, "42 道基础题   /   12 个随机变体   ·   每题 3 个布局", 16, MUTED)
        self.button(843, 18, 80, "[  上一组", pg.K_LEFTBRACKET)
        self.text(970, 34, f"布局 {layout + 1}", 16, MINT, anchor="center")
        self.button(1016, 18, 80, "下一组  ]", pg.K_RIGHTBRACKET)
        self.button(1106, 18, 76, "返回", pg.K_ESCAPE)
        page = selected // 9
        pos = pg.mouse.get_pos()
        mouse = tuple((a - b) / self.z for a, b in zip(pos, self.offset, strict=True))
        for j in range(9):
            index = 9 * page + j
            task = TASKS[index]
            x = 18 + (j % 3) * 392
            y = 74 + (j // 3) * 213
            rect = pg.Rect(x, y, 380, 200)
            active = selected == index
            if active:
                self.box(rect.inflate(4, 4), MINT, 9)
            self.box(rect, "#23303a" if rect.collidepoint(mouse) or active else PANEL, 8)
            thumb = preview(task, layout)
            if thumb:
                self.img.blit(thumb, (x + 12, y + 19))
            self.text(x + 243, y + 37, f"{index + 1:02} / 54", 15, MINT if active else MUTED, "mono")
            name = NAMES[index].split(" · ")[0]
            self.fit(x + 243, y + 78, name, 128, 19)
            self.text(
                x + 243, y + 108, "随机场景" if task.endswith("_random") else "基础场景", 14, MUTED
            )
            passed = (task, layout) in done
            self.text(
                x + 243,
                y + 161,
                "已通过" if passed else ("回车开始" if active else "选择"),
                15,
                MINT if passed or active else MUTED,
            )
            self.buttons.append((rect, ("select", index)))
        self.box((18, 720, 1164, 48), PANEL, 7)
        task = TASKS[selected]
        self.text(33, 744, NAMES[selected], 17, MINT)
        self.text(240, 744, task, 15, MUTED, "mono")
        self.text(1164, 744, f"已保存通过   {len(done)} / {len(TASKS) * 3}", 15, MINT, anchor="midright")
        self.button(18, 790, 119, "A    上一页", pg.K_a)
        self.text(192, 806, f"{page + 1} / 6", 17, TEXT, "mono", "center")
        self.button(248, 790, 119, "下一页    D", pg.K_d)
        self.text(
            403,
            806,
            "方向键选择    ·    滚轮翻页    ·    [  ] 换布局    ·    回车或点击开始    ·    Esc 返回",
            16,
            MUTED,
        )
        self.flip()

    def detail(self, s, timed):
        self.buttons = []
        self.box((125, 210, 950, 396), BG, 12)
        self.box((127, 212, 946, 392), PANEL, 11)
        self.text(159, 253, NAMES[TASKS.index(s.task)], 25, MINT)
        self.text(1040, 252, s.task, 17, MUTED, "mono", "midright")
        self.fit(159, 304, s.text, 878, 19)
        line = ""
        y = 350
        for word in s.judge.instruction.split() + [""]:
            if not word or font(17, "bold").size(line + " " + word)[0] > 878:
                self.text(159, y, line, 17, TEXT, "bold")
                y += 26
                line = ""
            line = (line + " " + word).strip()
        j = s.judge
        steps = f"{j.steps} / {j.env.step_lim}" if timed else f"{j.steps}  ·  练习不限步数"
        self.text(159, 451, "判题步数    " + steps, 17, MUTED)
        self.text(
            159,
            488,
            f"本地得分    {j.score:g} / 100        已完成阶段    {j.total - j.remaining} / {j.total}",
            17,
            MINT,
        )
        self.text(159, 557, "B   返回操作    ·    M   打开题库    ·    回车保存本地判题与截图", 16, TEXT)
        self.flip()

    def reticle(self, box, i, session):
        cam = session.model.cameras.get_index(CAMERAS[i])
        ext = session.model.get_camera_poses(session.data)[cam]
        tcp = session.tcp(session.active)[0]
        x, y, z = Rot.from_quat(ext[3:]).inv().apply(tcp - ext[:3])
        if z >= -0.01:
            return
        fx, fy = (288.1325, 288.1325) if i == 0 else (397.0413, 397.0413)
        u = round(box.centerx - fx * x / z * box.w / 640)
        v = round(box.centery + fy * y / z * box.h / 480)
        if box.inflate(-24, -24).collidepoint(u, v):
            for a, b in [(1, 0), (-1, 0), (0, -1), (0, 1)]:
                for ink, thick in [(BLACK, 4), (MINT, 2)]:
                    pg.draw.line(self.img, ink, (u + 4 * a, v + 4 * b), (u + 11 * a, v + 11 * b), thick)

    def draw(self, s, frames, paused, fine, notice, focus=True, timed=False, details=False):
        self.buttons = []
        self.img.fill(BG)
        self.img.blit(self.logo, (16, 14))
        self.text(60, 29, "RoboDojo", 24, TEXT, "bold")
        self.text(191, 30, "ARX X5   /   EEF", 16, MUTED, "bold")
        self.button(380, 14, 90, "1   左臂", pg.K_1, s.active == 0)
        self.button(474, 14, 90, "2   右臂", pg.K_2, s.active == 1)
        self.button(588, 14, 100, "T   预备位", pg.K_t)
        self.button(693, 14, 108, "H   双臂归位", pg.K_h)
        self.button(806, 14, 85, "R   重置", pg.K_r)
        self.button(896, 14, 88, "P   继续" if paused else "P   暂停", pg.K_p, paused)
        live = GOLD if paused else MINT
        pg.draw.circle(self.img, live, (1018, 30), 4)
        self.text(
            1032,
            30,
            "暂停" if paused else (f"{self.fps:.0f} FPS" if self.fps else "LIVE"),
            15,
            live,
            "mono" if not paused else "cn",
        )
        self.text(
            1181, 30, f"{int(s.elapsed // 60):02}:{int(s.elapsed % 60):02}", 17, TEXT, "mono", "midright"
        )
        self.box((16, 60, 1168, 38), PANEL)
        self.button(20, 63, 91, "M   题库", pg.K_m)
        self.fit(121, 79, NAMES[TASKS.index(s.task)], 150, 17)
        self.text(278, 79, f"{s.number + 1} / 3", 15, MUTED, "mono")
        self.fit(345, 79, s.text, 580, 16)
        self.buttons.append((pg.Rect(116, 60, 815, 38), pg.K_b))
        state = "通过" if s.solved else s.status
        self.fit(
            933,
            79,
            state,
            161,
            15,
            MINT if s.solved else GOLD if s.lifted or not s.judge.env.success[0] else MUTED,
        )
        self.text(1171, 79, f"{s.judge.score:g} 分", 16, MINT, anchor="midright")
        for n, i in enumerate(self.order()):
            box = RECTS[n].copy()
            if n:
                box.inflate_ip(-4, -4)
            selected = i == 1 + s.active
            if selected:
                self.box(box.inflate(4, 4), MINT, 3)
            self.img.blit(pg.transform.smoothscale(frames[i], box.size), box)
            if self.guides:
                x, y = box.x + 12, box.y + 12
                self.box((x, y, 103 if selected else 88, 28), BLACK, 5)
                if selected:
                    pg.draw.circle(self.img, MINT, (x + 13, y + 14), 4)
                self.text(x + (26 if selected else 11), y + 14, VIEWS[i], 15, MINT if selected else TEXT)
                if selected or i == 0:
                    self.reticle(box, i, s)
            if paused:
                self.box((box.centerx - 54, box.centery - 16, 108, 32), BLACK)
                self.text(*box.center, "P   继续" if focus else "点窗口继续", 16, GOLD, anchor="center")
        self.box((16, 695, 1168, 44), PANEL)
        tcp = s.tcp(s.active)[0] * 1000.0
        self.text(29, 717, ("左" if s.active == 0 else "右") + "臂 TCP", 16, MINT)
        self.text(132, 717, f"X {tcp[0]:6.1f}   Y {tcp[1]:6.1f}   Z {tcp[2]:6.1f}", 15, TEXT, "mono")
        self.text(450, 717, "距桌面", 15, MUTED)
        self.text(515, 717, f"{tcp[2] - TABLE_Z * 1000:5.1f} mm", 15, TEXT, "mono")
        gap = max(0.0, sum(s.data.dof_pos[8 * s.active + 6 : 8 * s.active + 8]) * 1000.0)
        self.text(640, 717, "指间距", 15, MUTED)
        self.text(706, 717, f"{gap:4.1f} mm", 15, TEXT, "mono")
        self.box((792, 714, 58, 6), EDGE, 3)
        self.box((792, 714, int(min(1.0, gap / (2 * OPEN * 1000)) * 58), 6), MINT, 3)
        message = ""
        if notice:
            message = notice
        elif s.solved:
            message = "已完成 · 回车保存结果"
        elif not s.judge.env.success[0] or s.judge.env.unstable:
            message = "本次未通过 · R 重试"
        elif s.expired:
            message = "已到步数上限 · 回车保存"
        elif timed:
            message = f"限步  {s.judge.steps} / {s.judge.env.step_lim}"
        elif s.limited:
            message = "已到运动边界，反向移动"
        elif any(s.autos):
            message = "移动中 · 按 WASD 中断"
        elif s.placed and not s.home:
            message = "请松开夹爪并按 H 归位"
        elif not message and s.home:
            message = "按 T 转为垂直抓取姿态"
        self.text(
            1168,
            717,
            message or ("精调  20 mm/s" if fine else "平移  125 mm/s"),
            15,
            GOLD if s.limited else MINT,
            anchor="midright",
        )
        for x, key, cap in [
            (21, "W S", "前后"),
            (135, "A D", "左右"),
            (245, "Q E", "下降 / 上升"),
            (407, "SPACE", "开合夹爪"),
            (577, "I K", "俯仰"),
            (686, "J L", "偏航"),
            (795, "U O", "滚转"),
            (905, "SHIFT", "按住精调"),
            (1080, "TAB", "切臂"),
        ]:
            self.hint(x, 766, key, cap, key == "SHIFT" and fine)
        for x, key, cap in [
            (21, "M", "题库"),
            (115, "N", "换题"),
            (210, "[ ]", "换布局"),
            (333, "V", "主画面"),
            (448, "C", "辅助线"),
            (553, "F G", "夹爪"),
            (662, "B", "题意"),
            (756, "ENTER", "保存判题"),
            (908, "ESC", "退出"),
        ]:
            self.hint(x, 808, key, cap)
        self.button(1048, 792, 132, "Z   流畅模式" if self.fast else "Z   画质模式", pg.K_z, self.fast)
        if details:
            self.detail(s, timed)
        else:
            self.flip()
