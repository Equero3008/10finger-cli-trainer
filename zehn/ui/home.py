"""Start screen: today's progress and the main menu."""
from __future__ import annotations

from .. import analysis, course, flows, layout
from ..report import fmt_duration
from . import actions, keyboard as kb, widgets
from .app import Screen

ITEMS = (
    ("continue", "Continue course"),
    ("lessons", "Lessons"),
    ("smart", "Smart practice"),
    ("test", "Speed test"),
    ("texts", "Text practice"),
    ("stats", "Statistics"),
    ("settings", "Settings"),
    ("guide", "Technique guide"),
    ("quit", "Quit"),
)


class HomeScreen(Screen):
    timeout = 5000

    def __init__(self, app):
        super().__init__(app)
        self.sel = 0

    def _desc(self, key: str) -> str:
        st = self.store
        if key == "continue":
            cur = course.current(st)
            return f"Lesson {cur.index} · {cur.title}" if cur else "course complete"
        if key == "lessons":
            return f"{course.passed_count(st)}/{len(course.LESSONS)} passed · {self.theme.g.star_on} {course.stars_total(st)}"
        if key == "smart":
            last = course.covered(st)
            if last is None:
                return "unlocks after lesson 1"
            weak = analysis.weak_keys(st.keys, last.chars)
            return "focus: " + "  ".join(analysis.char_name(c) for c in weak) if st.keys else "drills built from your weakest keys"
        if key == "test":
            secs = st.settings["test_seconds"]
            tests = st.history("test", complete_only=True, this_layout=True)
            last = f" · last {tests[-1]['wpm']:.0f} wpm" if tests else " · take one now as your baseline"
            return f"{secs} s common words{last}"
        if key == "texts":
            return "Fachtexte, English, code, clipboard, your own files"
        if key == "stats":
            n = st.streak()
            return f"{fmt_duration(st.total_secs())} practised · streak {n} day{'' if n == 1 else 's'}"
        if key == "settings":
            s = st.settings
            lang = {"de": "Deutsch", "en": "English", "mix": "mixed"}.get(s["language"], "")
            return f"{layout.ACTIVE.short} · {lang} · {s['error_mode']} mode · {s['length']} lessons"
        if key == "guide":
            return "posture · rules · retraining plan · Mac keys"
        return ""

    def draw(self, cv) -> None:
        t, st = self.theme, self.store
        width = min(cv.w - 4, 80)
        x = (cv.w - width) // 2
        logo = widgets.logo(t.ascii)
        size = kb.fit(width, 5, allow_tall=False, ascii=t.ascii)
        show_kb = bool(size) and cv.h >= len(logo) + 3 + len(ITEMS) + 8 + 1
        compact = cv.h < len(logo) + 3 + len(ITEMS) + 2
        content_h = (3 if compact else len(logo) + 3) + len(ITEMS) + (8 if show_kb else 0)
        y = max(0, (cv.h - 1 - content_h) // 2)

        if compact:
            cv.segments(y, x, [("zehn", t.accent_b), (f"  10-finger touch typing · {layout.NAME}", t.dim)])
            y += 1
        else:
            for i, line in enumerate(logo):
                cv.put(y + i, x, line, t.accent_b)
            lx = x + len(logo[0]) + 3
            ty = y + len(logo) - 3
            cv.put(ty, lx, "10-finger touch typing", t.bold)
            cv.put(ty + 1, lx, layout.NAME, t.dim)
            y += len(logo) + 1
        mins, goal = st.minutes_today(), st.settings["daily_goal"]
        xx = cv.put(y, x, "Today  ", t.dim)
        widgets.progress(cv, y, xx, 18, min(1.0, mins / goal), t.ok if mins >= goal else t.accent, t.faint)
        xx = cv.put(y, xx + 19, f"{mins:.0f}/{goal} min", t.text)
        streak = st.streak()
        if streak:
            cv.put(y, xx + 4, f"streak {streak} day{'s' if streak != 1 else ''}", t.accent)

        y += 1 if compact else 2
        for i, (key, label) in enumerate(ITEMS):
            selected = i == self.sel
            cv.put(y, x, str(i + 1), t.faint)
            if selected:
                cv.put(y, x + 2, t.g.marker, t.accent_b)
                cv.put(y, x + 4, f" {label:<17}", t.sel)
            else:
                cv.put(y, x + 4, f" {label:<17}", t.text)
            desc = self._desc(key)
            cv.put(y, x + 24, desc[: max(0, width - 24)], t.text if selected else t.dim)
            y += 1

        # the keyboard as far as the course got
        if show_kb:
            unit, tall = size
            kw, kh = kb.dims(unit, tall, t.ascii)
            cur = course.current(st)
            enabled = kb.enabled_keys(cur.chars) if cur else None
            targets = set()
            if cur:
                for ch in cur.new:
                    targets |= kb.target_for(ch)[0]
            ky = y + 1
            kx = (cv.w - kw) // 2
            kb.draw(cv, ky, kx, unit, tall, enabled=enabled, targets=targets)
            caption = ("keys you haven't learned are dimmed · next lesson's keys highlighted" if t.ascii
                       else "learned keys in colour · next lesson's keys highlighted")
            cv.center(ky + kh, caption, t.faint)

        if not st.history():
            foot = "New here? Read the Technique guide (8) first — it takes two minutes."
            cv.center(cv.h - 1, foot[: cv.w - 2], t.accent)
        else:
            cv.put(cv.h - 1, x, "↑↓ move · Enter open · 1–9 shortcut · q quit", t.faint)

    def on_key(self, key: str) -> None:
        if key in ("<up>", "k"):
            self.sel = (self.sel - 1) % len(ITEMS)
        elif key in ("<down>", "j", "<tab>"):
            self.sel = (self.sel + 1) % len(ITEMS)
        elif key in ("<enter>", " ", "<right>"):
            self.activate(ITEMS[self.sel][0])
        elif key.isdigit() and 1 <= int(key) <= len(ITEMS):
            self.sel = int(key) - 1
            self.activate(ITEMS[self.sel][0])
        elif key == "q":
            self.app.quit()

    def activate(self, key: str) -> None:
        app = self.app
        if key == "continue":
            actions.continue_course(app)
        elif key == "lessons":
            from .lessons import LessonsScreen
            app.push(LessonsScreen(app))
        elif key == "smart":
            actions.start(app, flows.smart_run(self.store))
        elif key == "test":
            actions.start(app, flows.test_run(self.store))
        elif key == "texts":
            from .practice import TextsScreen
            app.push(TextsScreen(app))
        elif key == "stats":
            from .stats import StatsScreen
            app.push(StatsScreen(app))
        elif key == "settings":
            from .settings import SettingsScreen
            app.push(SettingsScreen(app))
        elif key == "guide":
            from .guide import GuideScreen
            app.push(GuideScreen(app))
        elif key == "quit":
            app.quit()
