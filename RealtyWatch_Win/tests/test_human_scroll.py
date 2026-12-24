"""Тесты параметров плавной прокрутки и таймаута клика (v1.9.7)."""
import inspect
import random
import unittest

from app import human, net


class _FakeMouse:
    def __init__(self):
        self.wheels = []
        self.moves = []

    def wheel(self, dx, dy):
        self.wheels.append(dy)

    def move(self, x, y):
        self.moves.append((x, y))


class _FakePage:
    def __init__(self):
        self.mouse = _FakeMouse()
        self.scroll_y = 0

    def evaluate(self, js):
        if "innerWidth" in js:
            return [1280, 900]
        return self.scroll_y >= 10000


class HumanScrollSpeedTests(unittest.TestCase):
    def test_defaults_updated_for_v197(self):
        self.assertEqual(inspect.signature(human.Mouse.read_down).parameters["max_bursts"].default, 20)
        self.assertEqual(inspect.signature(net.Browser.scroll_through).parameters["max_bursts"].default, 20)
        self.assertEqual(inspect.signature(net.Browser.click_through).parameters["timeout"].default, 25)

    def test_read_down_steps_and_respects_max_bursts(self):
        orig_scale = human.TIME_SCALE
        human.TIME_SCALE = 0.0
        random.seed(42)
        try:
            page = _FakePage()
            m = human.Mouse(page)
            checks = {"n": 0}

            def at_bottom():
                checks["n"] += 1
                return False

            m.read_down(at_bottom)
            self.assertEqual(checks["n"], 20)
            self.assertGreater(len(page.mouse.wheels), 50)
            self.assertTrue(all(abs(dy) == human.WHEEL_NOTCH for dy in page.mouse.wheels))
        finally:
            human.TIME_SCALE = orig_scale

    def test_scroll_through_passes_default_max_bursts(self):
        seen = {}

        class _FakeMouseObj:
            def read_down(self, at_bottom, max_bursts):
                seen["max_bursts"] = max_bursts

            def wait(self, s):
                seen["wait"] = s

        b = net.Browser("avito", lambda h, u: False, lambda m: None, None)
        b.mouse = _FakeMouseObj()
        b.page = _FakePage()
        b.scroll_through()
        self.assertEqual(seen.get("max_bursts"), 20)


if __name__ == "__main__":
    unittest.main()
