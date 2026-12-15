import unittest
from types import SimpleNamespace

from zehn import course, layout
from zehn.ui import keyboard as kb, widgets
from zehn.ui.theme import Glyphs


class FakeCanvas:
    """Collects what would be drawn, without curses."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.grid = [[" "] * w for _ in range(h)]
        self.t = SimpleNamespace(ascii=True, g=Glyphs(True), faint=1, text=0, bold=2, key_off=3,
                                 key_wrong=4, key=lambda f, s="normal", alt=False: {"target": 5, "off": 3}.get(s, 0),
                                 heat=lambda lvl: lvl)

    def put(self, y, x, s, attr=0):
        assert 0 <= y < self.h and 0 <= x and x + len(s) <= self.w, (y, x, s)
        for i, ch in enumerate(s):
            self.grid[y][x + i] = ch
        return x + len(s)

    def lines(self):
        return ["".join(r).rstrip() for r in self.grid]


class AsciiDesignTest(unittest.TestCase):
    def tearDown(self):
        course.use(layout.DEFAULT)

    def test_keyboard_fits_and_shows_every_letter(self):
        for lid in layout.LAYOUTS:
            course.use(lid)
            for unit, tall in kb.ASCII_SIZES:
                w, h = kb.dims(unit, tall, ascii=True)
                cv = FakeCanvas(w, h)
                kb.draw(cv, 0, 0, unit, tall, targets={"f"}, heat=None)
                text = "\n".join(cv.lines())
                with self.subTest(layout=lid, unit=unit, tall=tall):
                    for ch in "qwertasdfgxcvbnm":
                        self.assertIn(ch, text)
                    self.assertTrue(all(ord(c) < 128 or c in layout.TYPEABLE for c in text))

    def test_boxed_keys_line_up(self):
        cv = FakeCanvas(*kb.dims(6, True, ascii=True))
        kb.draw(cv, 0, 0, 6, True)
        lines = cv.lines()
        self.assertTrue(lines[0].lstrip().startswith("_____"))
        self.assertTrue(lines[1].startswith("|  ^  |  1  |"))
        self.assertTrue(lines[2].startswith("|_____|_____|"))
        self.assertTrue(all(line.endswith("|") for line in lines[1:]))

    def test_fit_prefers_boxed_and_falls_back(self):
        self.assertEqual(kb.fit(100, 20, ascii=True), (6, True))
        self.assertEqual(kb.fit(70, 20, ascii=True), (4, True))
        self.assertEqual(kb.fit(80, 6, ascii=True), (5, False))
        self.assertIsNone(kb.fit(40, 6, ascii=True))

    def test_widgets(self):
        self.assertEqual(len(set(map(len, widgets.ASCII_LOGO))), 1)
        self.assertEqual(widgets.big("42", ascii=True), ["     _ ", "|_|  _|", "  | |_ "])
        self.assertTrue(set(widgets.sparkline([1, 5, 9], ascii=True)) <= set(widgets.ASCII_SPARK))
        self.assertEqual(widgets.vbars([0, 4, 8], 2, ascii=True), ["  #", " ##"])


if __name__ == "__main__":
    unittest.main()
