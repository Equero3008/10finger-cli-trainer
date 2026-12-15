"""Clipped drawing on a curses window."""
from __future__ import annotations

import curses
import textwrap
from typing import Iterable, List, Optional, Sequence, Tuple

Segments = Sequence[Tuple[str, int]]


class Canvas:
    def __init__(self, win, theme):
        self.win = win
        self.t = theme
        self.h, self.w = win.getmaxyx()

    def put(self, y: int, x: int, s: str, attr: int = 0) -> int:
        """Write s at (y, x), clipped to the window. Returns the x after s."""
        end = x + len(s)
        if not s or y < 0 or y >= self.h or x >= self.w:
            return end
        if x < 0:
            s, x = s[-x:], 0
        s = s[: self.w - x]
        if s:
            try:
                self.win.addstr(y, x, s, attr)
            except curses.error:
                pass  # writing the bottom-right cell raises after drawing
        return end

    def segments(self, y: int, x: int, segs: Segments) -> int:
        for text, attr in segs:
            x = self.put(y, x, text, attr)
        return x

    def center(self, y: int, s: str, attr: int = 0, x0: int = 0, width: Optional[int] = None) -> int:
        width = self.w - x0 if width is None else width
        x = x0 + max(0, (width - len(s)) // 2)
        self.put(y, x, s, attr)
        return x

    def center_segments(self, y: int, segs: Segments, x0: int = 0, width: Optional[int] = None) -> int:
        width = self.w - x0 if width is None else width
        total = sum(len(t) for t, _ in segs)
        return self.segments(y, x0 + max(0, (width - total) // 2), segs)

    def fill(self, y: int, x: int, w: int, attr: int = 0) -> None:
        if w > 0:
            self.put(y, x, " " * w, attr)

    def hline(self, y: int, x: int, w: int, attr: int = 0, ch: str = "─") -> None:
        if w > 0:
            self.put(y, x, ch * w, attr)

    def box(self, y: int, x: int, h: int, w: int, attr: int = 0, title: str = "") -> None:
        tl, tr, bl, br, hz, vt = self.t.g.box
        self.put(y, x, tl + hz * (w - 2) + tr, attr)
        for i in range(1, h - 1):
            self.put(y + i, x, vt, attr)
            self.put(y + i, x + w - 1, vt, attr)
        self.put(y + h - 1, x, bl + hz * (w - 2) + br, attr)
        if title:
            self.put(y, x + 2, f" {title} ", attr)

    def clear(self, y: int, x: int, h: int, w: int, attr: int = 0) -> None:
        for i in range(h):
            self.fill(y + i, x, w, attr)


def wrap(text: str, width: int) -> List[str]:
    return textwrap.wrap(text, max(10, width)) or [""]
