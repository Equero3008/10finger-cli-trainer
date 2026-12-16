"""The typing screen: text, live stats, finger hint and keyboard."""
from __future__ import annotations

import curses
import time
from typing import List, Optional, Tuple

from .. import layout
from ..engine import IDLE_CAP, Session
from ..flows import Run
from . import keyboard as kb, widgets
from .app import Screen

TEXT_WIDTH = 72
HESITATE_SECS = 2.0  # "when stuck" mode: show the keyboard after this long without a key
KB_MODES = ("always", "hesitate", "never")
KB_MODE_NAMES = {"always": "always", "hesitate": "when stuck", "never": "hidden"}


def wrap_positions(text: str, width: int) -> List[Tuple[int, int]]:
    """Split text into lines of at most `width` characters; each line keeps
    its trailing space so the cursor can sit on it."""
    lines = []
    start, n = 0, len(text)
    while start < n:
        if n - start <= width:
            lines.append((start, n))
            break
        cut = text.rfind(" ", start, start + width)
        if cut <= start:
            cut = start + width - 1
        lines.append((start, cut + 1))
        start = cut + 1
    return lines or [(0, 0)]


def hint_segments(theme, ch: Optional[str]) -> list:
    st = layout.stroke(ch) if ch else None
    if st is None:
        return []
    if ch == " ":
        return [(f" {theme.g.space} ", theme.key(layout.TH, "target")), ("  space bar · either thumb", theme.dim)]
    segs = [(f" {ch} ", theme.key(st.finger, "target")), ("  ", 0),
            (layout.FINGER_NAME[st.finger], theme.finger_fg(st.finger))]
    r = layout.reach(st)
    if r and r != "home key":
        segs.append((f" · {r}", theme.dim))
    elif r:
        segs.append((" · home key", theme.dim))
    for m in st.modifiers():
        sym, who = layout.modifier_text(m)
        segs += [("  + ", theme.dim), (sym, theme.accent_b), (f" ({who})", theme.dim)]
    if st.dead:
        segs.append(("  · dead key: shows up with the next key", theme.warn))
    return segs


class TypingScreen(Screen):
    timeout = 100

    def __init__(self, app, run: Run):
        super().__init__(app)
        self.run = run
        s = app.settings
        self.session = Session(run.text, mode=s["error_mode"], time_limit=run.time_limit,
                               idle_cap=None if run.time_limit else IDLE_CAP)
        self.paused = False
        self.enabled = kb.enabled_keys(run.keys) if run.keys else None
        self._wrapped: Tuple[int, List[Tuple[int, int]]] = (0, [])

    # Input ----------------------------------------------------------------
    def on_key(self, key: str) -> None:
        if self.paused:
            self._pause_key(key)
            return
        s = self.session
        if key == "<esc>":
            self.paused = True
            return
        if key == "<bs>":
            s.backspace()
            return
        if len(key) != 1 or not key.isprintable():
            return
        if s.type(key) == "wrong" and self.app.settings.get("bell"):
            curses.beep()
        if s.done:
            self._finish()

    def tick(self) -> None:
        if not self.paused and self.session.check_time():
            self._finish()

    def _pause_key(self, key: str) -> None:
        if key in ("<enter>", "<esc>", " "):
            self.paused = False
            self.session.resume()
        elif key == "r":
            again = self.run.again() if self.run.again else self.run
            if isinstance(again, str):
                self.app.toast(again, error=True)
                return
            self.app.replace(TypingScreen(self.app, again))
        elif key == "k":
            cur = self.app.settings.get("keyboard", "always")
            nxt = KB_MODES[(KB_MODES.index(cur) + 1) % len(KB_MODES)] if cur in KB_MODES else "always"
            self.store.set_setting("keyboard", nxt)
        elif key == "q":
            s = self.session
            if s.pos >= 20:  # keep the practice time and key stats of a stopped session
                self.store.record(s.summary(), self.run.mode, self.run.ref, self.run.title, partial=True)
            self.app.pop()

    def _finish(self) -> None:
        from .results import ResultsScreen
        self.app.replace(ResultsScreen(self.app, self.run, self.session))

    # Drawing --------------------------------------------------------------
    def _lines(self, width: int) -> List[Tuple[int, int]]:
        if self._wrapped[0] != width:
            self._wrapped = (width, wrap_positions(self.run.text, width))
        return self._wrapped[1]

    def _keyboard_visible(self, now: float) -> bool:
        mode = self.app.settings.get("keyboard", "always")
        s = self.session
        if mode == "always":
            return True
        recent_wrong = bool(s.last_wrong and now - s.last_wrong[1] < 1.0)
        if mode == "hesitate":
            return s.started_at is None or s.idle(now) > HESITATE_SECS or s.wrong_streak > 0 or recent_wrong
        return s.wrong_streak >= 3

    def draw(self, cv) -> None:
        t, s = self.theme, self.session
        now = time.monotonic()
        self._header(cv, now)

        text_w = min(TEXT_WIDTH, cv.w - 6)
        lines = self._lines(text_w)
        body_h = cv.h - 3                      # minus header, progress, footer
        spaced = body_h >= 17
        text_h = 7 if spaced else 3
        size = kb.fit(cv.w, body_h - text_h - 5, ascii=t.ascii)
        kb_h = kb.dims(*size, t.ascii)[1] if size else 0
        block = text_h + 3 + (kb_h + 1 if size else 0)
        y0 = 2 + max(0, (body_h - block) // 2)

        # text
        cur = next((i for i, (a, b) in enumerate(lines) if a <= s.pos < b), len(lines) - 1)
        slots = (cur - 1, cur, cur + 1, cur + 2) if spaced else (cur, cur + 1)
        tx = (cv.w - text_w) // 2
        recent_wrong = bool(s.last_wrong and now - s.last_wrong[1] < 0.35)
        for k, li in enumerate(slots):
            if 0 <= li < len(lines):
                self._text_line(cv, y0 + 2 * k, tx, lines[li], recent_wrong)

        # finger hint and keyboard
        visible = self._keyboard_visible(now)
        hy = y0 + text_h + 1
        exp = s.expected
        if visible and self.app.settings.get("finger_hint", True):
            cv.center_segments(hy, hint_segments(t, exp))
        if size and visible:
            unit, tall = size
            kw, _ = kb.dims(unit, tall, t.ascii)
            targets, labels = kb.target_for(exp)
            wrong_id = None
            if s.last_wrong and now - s.last_wrong[1] < 0.45:
                wst = layout.stroke(s.last_wrong[0])
                wrong_id = wst.key.id if wst else None
            kb.draw(cv, hy + 2, (cv.w - kw) // 2, unit, tall, targets=targets, labels=labels,
                    wrong=wrong_id, enabled=self.enabled)

        self._footer(cv, now)
        if self.paused:
            self._pause_box(cv)

    def _text_line(self, cv, y: int, x: int, span: Tuple[int, int], recent_wrong: bool) -> None:
        t, s = self.theme, self.session
        a, b = span
        text = self.run.text
        for i in range(a, b):
            ch = text[i]
            if i < s.pos:
                if s.mode == "free" and s.typed[i] != ch:
                    attr, ch = t.wrong, ("·" if ch == " " else ch)
                elif i in s.err_pos:
                    attr = t.typed_fixed
                else:
                    attr = t.typed
            elif i == s.pos:
                attr = t.cursor_bad if recent_wrong else t.cursor
            else:
                attr = t.todo
            cv.put(y, x + i - a, ch, attr)

    def _header(self, cv, now: float) -> None:
        t, s = self.theme, self.session
        cv.fill(0, 0, cv.w, t.bar)
        secs = s.elapsed(now)
        if s.time_limit:
            clock = f"{widgets.fmt_secs(max(0.0, s.time_limit - secs))} left"
        elif s.started_at is not None and s.idle(now) > IDLE_CAP:
            clock = "paused"
        else:
            clock = widgets.fmt_secs(secs)
        wpm = f"{s.wpm(now):.0f} wpm" if s.pos >= 5 else "– wpm"
        acc = f"{s.accuracy():.1f} %" if s.strokes else "– %"
        right = f"{clock}   {wpm}   {acc} "
        rx = cv.w - len(right) - 1
        x = cv.put(0, 1, " zehn ", t.bar_b)
        title = self.run.title
        room = rx - x - 3
        if len(title) > room:
            title = title[: max(0, room - len(t.g.ellipsis))] + t.g.ellipsis
        cv.put(0, x + 1, title, t.bar)
        cv.put(0, rx, right, t.bar_b)
        frac = min(1.0, secs / s.time_limit) if s.time_limit else s.pos / len(s.text)
        widgets.progress(cv, 1, 0, cv.w, frac, t.accent, t.faint)

    def _footer(self, cv, now: float) -> None:
        t, s = self.theme, self.session
        y = cv.h - 1
        cv.segments(y, 1, [("Esc", t.accent_b), (" pause", t.dim)])
        mode = "block mode" if s.mode == "block" else "free mode · ⌫ fixes"
        cv.put(y, cv.w - len(mode) - 2, mode, t.faint)
        if s.started_at is None:
            msg, attr = f"Fingers on {layout.ACTIVE.home_text()} — the clock starts with your first key", t.accent
        elif not s.time_limit and s.idle(now) > IDLE_CAP:
            msg, attr = "paused — just continue typing", t.accent
        elif self.run.mode == "smart" and self.run.focus:
            msg, attr = "focus: " + "  ".join("space" if c == " " else c for c in self.run.focus), t.dim
        else:
            msg, attr = "", 0
        if msg and len(msg) < cv.w - 30:
            cv.center(y, msg, attr)

    def _pause_box(self, cv) -> None:
        t = self.theme
        w, h = 46, 10
        x, y = (cv.w - w) // 2, (cv.h - h) // 2
        cv.clear(y, x, h, w, t.text)
        cv.box(y, x, h, w, t.accent, "Paused")
        mode = KB_MODE_NAMES.get(self.app.settings.get("keyboard", "always"), "")
        rows = [("Enter", "resume"), ("r", "restart with a new text"),
                ("k", f"keyboard: {mode}"), ("q", "stop and go back")]
        for i, (k, v) in enumerate(rows):
            cv.put(y + 2 + i * 1, x + 5, f"{k:<7}", t.accent_b)
            cv.put(y + 2 + i * 1, x + 13, v, t.text)
        cv.put(y + h - 3, x + 5, "Paused time doesn't count.", t.faint)
