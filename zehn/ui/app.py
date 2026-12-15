"""Main loop, key reading and the screen stack."""
from __future__ import annotations

import curses
import time
from typing import Callable, List, Optional

from .. import layout
from .canvas import Canvas
from .theme import Theme

MIN_W, MIN_H = 52, 14

_SPECIAL = {
    curses.KEY_UP: "<up>", curses.KEY_DOWN: "<down>", curses.KEY_LEFT: "<left>",
    curses.KEY_RIGHT: "<right>", curses.KEY_BACKSPACE: "<bs>", curses.KEY_ENTER: "<enter>",
    curses.KEY_RESIZE: "<resize>", curses.KEY_DC: "<del>", curses.KEY_HOME: "<home>",
    curses.KEY_END: "<end>", curses.KEY_PPAGE: "<pgup>", curses.KEY_NPAGE: "<pgdn>",
    curses.KEY_BTAB: "<btab>",
}
_CONTROL = {"\n": "<enter>", "\r": "<enter>", "\x7f": "<bs>", "\b": "<bs>", "\t": "<tab>"}


class Screen:
    timeout = 1000  # ms between ticks while idle

    def __init__(self, app: "App"):
        self.app = app

    @property
    def theme(self):
        return self.app.theme

    @property
    def store(self):
        return self.app.store

    def draw(self, cv: Canvas) -> None:
        pass

    def on_key(self, key: str) -> None:
        pass

    def tick(self) -> None:
        pass


class App:
    def __init__(self, win, store):
        self.win = win
        self.store = store
        self.theme = Theme(store.settings.get("design", "classic"))
        self.stack: List[Screen] = []
        self.running = True
        self._toast: Optional[tuple] = None
        if store.notice:
            self.toast(store.notice, error=True, secs=6)

    @property
    def settings(self):
        return self.store.settings

    # Screen stack ---------------------------------------------------------
    def push(self, screen: Screen) -> None:
        self.stack.append(screen)

    def pop(self) -> None:
        self.stack.pop()
        if not self.stack:
            self.running = False

    def replace(self, screen: Screen) -> None:
        if self.stack:
            self.stack[-1] = screen
        else:
            self.stack.append(screen)

    def home(self) -> None:
        del self.stack[1:]

    def quit(self) -> None:
        self.running = False

    def toast(self, msg: str, error: bool = False, secs: float = 3.5) -> None:
        self._toast = (msg, error, time.monotonic() + secs)

    # Loop -----------------------------------------------------------------
    def loop(self) -> None:
        while self.running and self.stack:
            screen = self.stack[-1]
            self.win.timeout(screen.timeout)
            self.render()
            key = self.read_key()
            if key is None:
                screen.tick()
            elif key == "<resize>":
                curses.update_lines_cols()
            else:
                screen.on_key(key)

    def render(self) -> None:
        self.win.erase()
        cv = Canvas(self.win, self.theme)
        if cv.h < MIN_H or cv.w < MIN_W:
            cv.center(cv.h // 2, "Please make the window a bit larger", self.theme.warn)
            cv.center(cv.h // 2 + 1, f"({cv.w}×{cv.h}, need {MIN_W}×{MIN_H})", self.theme.dim)
        else:
            self.stack[-1].draw(cv)
            if self._toast and time.monotonic() < self._toast[2]:
                msg, error, _ = self._toast
                text = f"  {msg}  "[: cv.w - 2]
                cv.center(cv.h - 2, text, self.theme.cursor_bad if error else self.theme.sel)
        self.win.noutrefresh()
        curses.doupdate()

    def read_key(self) -> Optional[str]:
        try:
            k = self.win.get_wch()
        except curses.error:
            return None
        if isinstance(k, int):
            return _SPECIAL.get(k, f"<{k}>")
        if k == "\x1b":
            # Terminals with "Option as Meta" send ESC + key for ⌥ characters.
            self.win.timeout(15)
            try:
                nxt = self.win.get_wch()
            except curses.error:
                return "<esc>"
            if isinstance(nxt, str) and nxt in layout.META_MAP:
                return layout.META_MAP[nxt]
            if nxt in ("[", "O"):  # raw cursor-key sequence (terminal not in keypad mode)
                seq = ""
                try:
                    while True:
                        c = self.win.get_wch()
                        if not isinstance(c, str):
                            break
                        seq += c
                        if c.isalpha() or c == "~" or len(seq) > 6:
                            break
                except curses.error:
                    pass
                return {"A": "<up>", "B": "<down>", "C": "<right>", "D": "<left>", "Z": "<btab>",
                        "5~": "<pgup>", "6~": "<pgdn>", "3~": "<del>", "H": "<home>", "F": "<end>"}.get(seq, "<ignored>")
            try:
                curses.unget_wch(nxt) if isinstance(nxt, str) else curses.ungetch(nxt)
            except (curses.error, OverflowError):
                pass
            return "<esc>"
        return _CONTROL.get(k, k)


def run(stdscr, store, start: Optional[Callable[[App], None]] = None) -> None:
    try:
        curses.curs_set(0)
    except curses.error:
        pass
    try:
        curses.set_escdelay(25)
    except (AttributeError, curses.error):
        pass
    stdscr.keypad(True)
    app = App(stdscr, store)
    from .home import HomeScreen
    app.push(HomeScreen(app))
    if start:
        start(app)
    app.loop()
