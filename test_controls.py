"""Exercise SDL key events and the real simulation without opening a window."""

import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
import motrixsim as mx
import numpy as np

from play import Driver, axes, pg
from simulator import TASKS, Session, angle, predicates


def setUpModule():
    mx.init_thread_pool(2)
    pg.display.init()
    pg.display.set_mode((16, 16))


def tearDownModule():
    pg.quit()


class Controls(unittest.TestCase):
    def setUp(self):
        # Replace only the video capture and display; use real IK, dynamics,
        # key event processing, and task evaluation throughout.
        with patch("play.Feeds"):
            self.d = Driver(
                SimpleNamespace(loading=lambda task: None, img=pg.display.get_surface()),
                None,
                SimpleNamespace(task=TASKS[0], layout=0, fast=False),
            )
        self.s = self.d.session

    def press(self, key, ticks, settle=20):
        pg.event.post(pg.event.Event(pg.KEYDOWN, key=key))
        self.assertTrue(self.d.events())
        self.s = self.d.session
        for _ in range(ticks):
            self.s.tick(*axes(self.d.keys | self.d.taps))
            self.d.taps.clear()
        pg.event.post(pg.event.Event(pg.KEYUP, key=key))
        self.assertTrue(self.d.events())
        self.assertFalse(self.d.keys)
        for _ in range(settle):
            self.s.tick()

    def sequence(self, *inputs):
        """Each pair is a key name and a hold time in 10 ms control ticks."""
        for name, ticks in inputs:
            self.press(pg.key.key_code(name), ticks)

    def next_task(self):
        with patch("play.Feeds"):
            self.press(pg.K_n, 1, settle=0)
        self.s = self.d.session

    def test_keyboard_stack(self):
        self.assertFalse(self.s.solved)
        self.press(pg.K_t, 140)
        for k, n in [("a", 45), ("s", 62), ("q", 102), ("space", 75), ("e", 100)]:
            self.press(pg.key.key_code(k), n)
        self.assertGreater(self.s.positions()[0, 2], 0.89)
        for k, n in [("d", 107), ("w", 47), ("q", 70), ("space", 75), ("e", 70)]:
            self.press(pg.key.key_code(k), n)
        self.assertEqual(self.s.status, "叠放 2 / 3")
        self.assertEqual(self.s.judge.score, 15)
        for k, n in [
            ("a", 44),
            ("w", 91),
            ("q", 100),
            ("space", 75),
            ("e", 100),
            ("d", 44),
            ("s", 91),
            ("q", 42),
            ("space", 75),
            ("e", 50),
            ("h", 300),
        ]:
            self.press(pg.key.key_code(k), n)
        self.assertTrue(self.s.solved)
        p = self.s.positions()
        np.testing.assert_allclose(np.diff(np.sort(p[:, 2])), 0.035, atol=0.001)
        with TemporaryDirectory() as folder, patch("play.ROOT", Path(folder)):
            self.d.key(pg.K_RETURN)
            data = json.loads(next(Path(folder).rglob("*.json")).read_text())
            self.assertTrue(data["passed"])
            self.assertEqual(data["score"], 100)
            self.assertTrue(next(Path(folder).rglob("*.png")).is_file())
        self.d.key(pg.K_r)
        self.assertFalse(self.s.solved)

    def test_keyboard_ordered_stack(self):
        self.next_task()
        self.assertEqual(self.s.task, "stack_blocks_by_language")
        # Leave the yellow cube on the table where both arms can reach it.
        self.sequence(("1", 2), ("t", 155), ("a", 45), ("w", 16), ("q", 102), ("space", 75))
        self.sequence(("e", 95), ("d", 285), ("s", 48), ("q", 93), ("space", 75), ("e", 90), ("h", 300))
        self.assertLess(abs(self.s.positions()[1, 0]), 0.002)
        # Stack yellow on blue, then put orange on top.
        self.sequence(("2", 2), ("t", 155), ("s", 32), ("a", 240), ("q", 102), ("space", 75))
        self.sequence(("e", 94), ("d", 62), ("w", 46), ("q", 64), ("space", 75), ("e", 72))
        self.sequence(("t", 155), ("a", 119), ("w", 59), ("q", 102), ("space", 75))
        self.sequence(("e", 96), ("a", 58), ("s", 46), ("q", 38), ("space", 75), ("e", 50), ("h", 300))
        self.assertTrue(self.s.solved)
        np.testing.assert_allclose(np.diff(self.s.positions()[:, 2]), 0.035, atol=0.001)

    def test_keyboard_push_t(self):
        self.next_task()
        self.next_task()
        self.assertEqual(self.s.task, "push_T")
        # Slide and rotate the stem while it stays on the table.
        self.sequence(("t", 155), ("a", 94), ("w", 26), ("l", 133), ("q", 108), ("space", 75))
        self.sequence(("d", 245), ("s", 61), ("j", 226), ("space", 75))
        self.assertTrue(self.s.placed, self.s.status)
        self.assertFalse(self.s.solved)
        self.sequence(("e", 95), ("h", 300))
        self.assertFalse(self.s.lifted)
        self.assertTrue(self.s.solved, self.s.status)

    def test_both_arms_and_rotation_about_tcp(self):
        for i in (0, 1):
            self.press([pg.K_1, pg.K_2][i], 1)
            self.press(pg.K_t, 140)
            other = self.s.tcp(1 - i)[0]
            xyz = self.s.tcp(i)[0]
            for key, axis in ((pg.K_j, 2), (pg.K_i, 0), (pg.K_u, 1)):
                r0 = self.s.tcp(i)[1]
                self.press(key, 8)
                self.assertGreater(angle(r0, self.s.tcp(i)[1]), 3.0)
                delta = (self.s.tcp(i)[1] * r0.inv()).as_rotvec()
                self.assertEqual(int(np.argmax(np.abs(delta))), axis)
                np.testing.assert_allclose(self.s.tcp(i)[0], xyz, atol=0.0002)
            self.press(pg.K_w, 24)
            np.testing.assert_allclose(self.s.tcp(i)[0], xyz + [0, 0.030, 0], atol=0.0002)
            np.testing.assert_allclose(self.s.tcp(1 - i)[0], other, atol=0.0002)

    def choose(self, task):
        with patch("play.Feeds"):
            self.d.key(pg.K_m)
            self.d.key(("select", TASKS.index(task)))
        self.s = self.d.session

    def test_gallery_and_details(self):
        self.d.key(pg.K_m)
        self.d.key(pg.K_d)
        self.d.key(pg.K_RIGHTBRACKET)
        self.assertEqual((self.d.menu_index, self.d.menu_layout), (9, 1))
        with patch("play.Feeds"):
            self.d.key(pg.K_RETURN)
        self.assertEqual((self.d.session.task, self.d.session.number), ("deposit_coin", 1))
        self.d.key(pg.K_b)
        self.assertTrue(self.d.details)
        self.d.key(pg.K_w)
        self.assertFalse(self.d.keys)
        self.d.key(pg.K_ESCAPE)
        self.assertFalse(self.d.details)

    def test_graphics_toggle_keeps_attempt(self):
        self.press(pg.K_t, 155)
        self.press(pg.K_d, 10)
        original = self.s
        state = self.s.data.dof_pos.copy()
        steps = self.s.judge.steps
        with patch("play.Feeds"):
            self.d.key(pg.K_z)
            self.assertTrue(self.d.ui.fast)
            self.d.key(pg.K_z)
        self.assertFalse(self.d.ui.fast)
        self.assertIs(original, self.d.session)
        self.assertEqual(steps, self.s.judge.steps)
        np.testing.assert_array_equal(state, self.s.data.dof_pos)

    def test_keyboard_pickup(self):
        self.choose("general_pickup")
        self.s.timed = True
        self.assertIn("剪刀", self.s.text)
        self.sequence(("2", 1), ("t", 155), ("d", 78), ("w", 90), ("q", 108), ("space", 75))
        self.assertFalse(self.s.solved)
        self.press(pg.K_e, 98)
        self.assertTrue(self.s.solved and self.s.expired)
        self.assertLess(self.s.judge.steps, 200)
        self.assertEqual(self.s.judge.score, 100)

    def test_keyboard_button_sequence(self):
        self.choose("press_by_number")
        self.s.timed = True
        for key, ticks in [
            ("1", 1),
            ("t", 155),
            ("space", 75),
            ("s", 16),
            ("d", 120),
            ("q", 92),
            ("e", 35),
            ("h", 240),
            ("2", 1),
            ("t", 155),
            ("space", 75),
            ("s", 16),
            ("a", 120),
            ("q", 92),
            ("e", 35),
            ("a", 120),
            *([("q", 35), ("e", 35)] * 9),
            ("d", 120),
            ("q", 35),
            ("e", 35),
        ]:
            self.press(pg.key.key_code(key), ticks, settle=5)
        self.assertEqual(self.s.judge.queries, [(1, 1), (9, 9), (2, 2)])
        self.assertFalse(self.s.solved)
        self.press(pg.K_h, 250)
        self.assertTrue(self.s.solved)
        self.assertEqual(self.s.judge.score, 100)
        self.assertLess(self.s.judge.steps, 700)

    def test_keyboard_overpress_fails_and_reset_clears(self):
        self.choose("press_by_number")
        self.sequence(
            ("1", 1), ("t", 155), ("space", 75), ("s", 16), ("d", 120), ("q", 92), ("e", 35), ("q", 35)
        )
        self.assertEqual(self.s.judge.queries[0], (2, 1))
        self.assertFalse(self.s.judge.env.success[0])
        self.assertFalse(self.s.solved)
        self.d.key(pg.K_r)
        self.assertTrue(self.s.judge.env.success[0])
        self.assertEqual(self.s.judge.steps, 0)

    def test_original_layouts_and_push(self):
        for task in ("stack_blocks", "stack_blocks_by_language", "push_T"):
            for n in range(3):
                s = Session(task, n)
                before = s.positions()
                s.preset()
                for _ in range(155):
                    s.tick()
                self.assertFalse(s.solved)
                self.assertTrue(np.isfinite(s.data.dof_pos).all())
                np.testing.assert_allclose(s.positions(), before, atol=0.0003)
                if task == TASKS[1]:
                    tower = np.array([[0.0, 0.0, 0.7825], [0.0, 0.0, 0.8175], [0.0, 0.0, 0.8525]])
                    self.assertTrue(predicates(task, s.layout, tower).all())
                    self.assertFalse(predicates(task, s.layout, tower[::-1]).all())
                if task == "push_T" and n == 0:
                    s.grip[0] = 0.0
                    for count, move in [
                        (150, [-1, 0, 0]),
                        (26, [0, 1, 0]),
                        (108, [0, 0, -1]),
                        (145, [1, 0, 0]),
                    ]:
                        for _ in range(count):
                            s.tick(move)
                        for _ in range(20):
                            s.tick()
                    self.assertGreater(s.positions()[0, 0] - before[0, 0], 0.1)
                    self.assertFalse(s.lifted)

    def test_focus_loss_and_pause(self):
        self.d.key(pg.K_a)
        pg.event.post(pg.event.Event(pg.WINDOWFOCUSLOST))
        self.d.events()
        self.assertFalse(self.d.keys or self.d.taps or self.d.focus)
        self.d.key(pg.K_p)
        self.d.key(pg.K_w)
        self.assertFalse(self.d.keys)


if __name__ == "__main__":
    unittest.main()
