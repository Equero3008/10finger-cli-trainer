"""The two designs: "ascii" (plain ASCII art, one accent colour; the default)
and "classic" (finger colours, block graphics). Designed for 256-colour terminals,
degrades to 8 colours."""
from __future__ import annotations

import curses
from typing import Dict, Tuple

from .. import layout

ACCENT = 214

# finger -> (key background, highlighted key background, text colour)
FINGER_COLORS: Dict[str, Tuple[int, int, int]] = {
    layout.LP: (132, 218, 175), layout.RP: (132, 218, 175),
    layout.LR: (136, 222, 179), layout.RR: (136, 222, 179),
    layout.LM: (65, 157, 114), layout.RM: (65, 157, 114),
    layout.LI: (67, 117, 74),
    layout.RI: (97, 183, 140),
    layout.TH: (241, 251, 248),
    layout.NO: (237, 245, 245),
}
HEAT = (71, 149, 221, 209, 196)  # good -> needs work

_BASIC8 = [(0, 0, 0), (205, 0, 0), (0, 205, 0), (205, 205, 0),
           (0, 0, 238), (205, 0, 205), (0, 205, 205), (229, 229, 229)]


def _rgb(n: int) -> Tuple[int, int, int]:
    if n < 16:
        return _BASIC8[n % 8]
    if n < 232:
        n -= 16
        lv = (0, 95, 135, 175, 215, 255)
        return lv[n // 36], lv[(n // 6) % 6], lv[n % 6]
    v = 8 + 10 * (n - 232)
    return v, v, v


def _to8(n: int) -> int:
    if n < 0:
        return n
    if n < 16:
        return n % 8
    r, g, b = _rgb(n)
    return min(range(8), key=lambda i: (r - _BASIC8[i][0]) ** 2 + (g - _BASIC8[i][1]) ** 2 + (b - _BASIC8[i][2]) ** 2)


class Glyphs:
    """Characters that differ between the designs."""

    def __init__(self, ascii: bool):
        self.ascii = ascii
        if ascii:
            self.bar_on, self.bar_off = "=", "-"
            self.box = ("+", "+", "+", "+", "-", "|")  # corners tl tr bl br, horizontal, vertical
            self.star_on, self.star_off = "*", "."
            self.marker, self.done, self.bullet = ">", "+", "*"
            self.left, self.right = "<", ">"
            self.page_on, self.page_off = "#", "."
            self.space, self.prompt, self.ellipsis = "_", ">", "..."
        else:
            self.bar_on, self.bar_off = "━", "─"
            self.box = ("╭", "╮", "╰", "╯", "─", "│")
            self.star_on, self.star_off = "★", "☆"
            self.marker, self.done, self.bullet = "▸", "✓", "•"
            self.left, self.right = "◂", "▸"
            self.page_on, self.page_off = "●", "○"
            self.space, self.prompt, self.ellipsis = "␣", "›", "…"


DESIGNS = ("ascii", "classic")


class Theme:
    def __init__(self, design: str = "ascii") -> None:
        self.design = design if design in DESIGNS else "ascii"
        self.ascii = self.design == "ascii"
        self.g = Glyphs(self.ascii)
        self.color = False
        self.rich = False
        self._default_ok = False
        self._pairs: Dict[Tuple[int, int], int] = {}
        self._cache: Dict[tuple, int] = {}
        try:
            if curses.has_colors():
                curses.start_color()
                try:
                    curses.use_default_colors()
                    self._default_ok = True
                except curses.error:
                    pass
                self.color = True
                self.rich = curses.COLORS >= 256
        except curses.error:
            pass
        self._build()

    def attr(self, fg: int = -1, bg: int = -1, flags: str = "") -> int:
        a = 0
        for f in flags:
            a |= {"b": curses.A_BOLD, "u": curses.A_UNDERLINE, "r": curses.A_REVERSE, "d": curses.A_DIM}[f]
        if not self.color:
            return a
        if not self.rich:
            fg, bg = _to8(fg), _to8(bg)
        if not self._default_ok:
            fg = 7 if fg < 0 else fg
            bg = 0 if bg < 0 else bg
        key = (fg, bg)
        pair = self._pairs.get(key)
        if pair is None:
            pair = len(self._pairs) + 1
            try:
                if pair >= curses.COLOR_PAIRS:
                    raise curses.error
                curses.init_pair(pair, fg, bg)
            except (curses.error, ValueError, OverflowError):
                pair = 0
            self._pairs[key] = pair
        return curses.color_pair(pair) | a

    def _build(self) -> None:
        A = self.attr
        self.text = A()
        self.bold = A(-1, -1, "b")
        self.dim = A(245)
        self.faint = A(240)
        self.accent = A(ACCENT)
        self.accent_b = A(ACCENT, -1, "b")
        self.ok = A(114)
        self.ok_b = A(114, -1, "b")
        self.warn = A(221)
        self.bad = A(203)
        self.bad_b = A(203, -1, "b")
        self.bar = A(252, 236)
        self.bar_b = A(ACCENT, 236, "b")
        self.bar_dim = A(245, 236)
        self.sel = A(16, ACCENT, "b")
        self.typed = A(243)
        self.typed_fixed = A(209, -1, "u")
        self.cursor = A(16, ACCENT, "b")
        self.cursor_bad = A(231, 160, "b")
        self.todo = A()
        self.wrong = A(231, 124)
        self.key_off = A(242, 236)
        self.key_wrong = A(231, 160, "b")
        self.star = A(ACCENT, -1, "b")
        self.star_off = A(239)
        if self.ascii:  # one accent colour, red only for mistakes, the rest is plain text
            self.ok = self.ok_b = self.bold
            self.warn = self.accent
            self.bar, self.bar_b, self.bar_dim = self.text, self.bold, self.dim
            self.sel = A(ACCENT, -1, "rb")
            self.cursor = A(ACCENT, -1, "rb")
            self.cursor_bad = A(203, -1, "rb")
            self.typed_fixed = A(203, -1, "u")
            self.wrong = A(203, -1, "r")
            self.key_off = A(240)
            self.key_wrong = A(203, -1, "rb")
            self.star, self.star_off = self.accent_b, self.faint
        if not self.color:
            self.sel = curses.A_REVERSE | curses.A_BOLD
            self.cursor = curses.A_REVERSE | curses.A_BOLD
            self.cursor_bad = curses.A_REVERSE | curses.A_UNDERLINE
            self.wrong = curses.A_UNDERLINE | curses.A_BOLD
            self.typed = curses.A_DIM

    def key(self, finger: str, state: str = "normal", alt: bool = False) -> int:
        """Key cap style. state: normal | target | off. alt: secondary legend."""
        ck = (finger, state, alt)
        if ck not in self._cache and self.ascii:
            self._cache[ck] = {"target": self.attr(ACCENT, -1, "rb"),
                               "off": self.attr(240)}.get(state, self.dim if alt else self.text)
        if ck not in self._cache:
            muted, bright, _ = FINGER_COLORS.get(finger, FINGER_COLORS[layout.NO])
            if state == "target":
                a = self.attr(16 if not alt else 238, bright, "b" if not alt else "")
                if not self.rich:
                    a |= curses.A_REVERSE | curses.A_BOLD
            elif state == "off":
                a = self.attr(242 if not alt else 239, 236)
            else:
                a = self.attr(231 if not alt else 250, muted)
            self._cache[ck] = a
        return self._cache[ck]

    def finger_fg(self, finger: str) -> int:
        if self.ascii:
            return self.bold
        return self.attr(FINGER_COLORS.get(finger, FINGER_COLORS[layout.NO])[2], -1, "b")

    def heat(self, level: int) -> int:
        level = max(0, min(4, level))
        if self.ascii:  # no colours: weight and reverse video instead
            return (self.text, self.text, self.bold, self.attr(-1, -1, "r"), self.attr(-1, -1, "rb"))[level]
        return self.attr(16, HEAT[level])
