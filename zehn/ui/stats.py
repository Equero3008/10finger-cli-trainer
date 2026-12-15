"""Statistics: practice time, trends, and keyboard heatmaps."""
from __future__ import annotations

from .. import analysis, course
from ..report import fmt_duration
from . import keyboard as kb, widgets
from .app import Screen

PAGES = ("Overview", "Mistakes", "Speed")


def plural(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


class StatsScreen(Screen):
    timeout = 5000

    def __init__(self, app):
        super().__init__(app)
        self.page = 0

    def draw(self, cv) -> None:
        t = self.theme
        width = min(cv.w - 4, 84)
        x = (cv.w - width) // 2
        cv.put(0, x, "Statistics", t.bold)
        tx = x + width
        for i in range(len(PAGES) - 1, -1, -1):
            label = f" {PAGES[i]} "
            tx -= len(label) + 1
            cv.put(0, tx, label, t.sel if i == self.page else t.dim)
        if self.page == 0:
            self._overview(cv, x, width)
        else:
            self._keys(cv, x, width, "errors" if self.page == 1 else "speed")
        cv.put(cv.h - 1, x, "← → / Tab switch page · Esc back", t.faint)

    def _overview(self, cv, x: int, width: int) -> None:
        t, st = self.theme, self.store
        hist = st.history()
        y = 2
        if not hist:
            cv.put(y, x, "Nothing recorded yet. Finish a lesson and come back.", t.dim)
            return
        streak = st.streak()
        cv.segments(y, x, [("Practice   ", t.dim), (fmt_duration(st.total_secs()), t.bold),
                           (f" in {plural(len(hist), 'session')} · "
                            f"{sum(h['chars'] for h in hist):,} keys".replace(",", "."), t.text),
                           (f" · streak {plural(streak, 'day')}", t.accent)])
        y += 1
        mins, goal = st.minutes_today(), st.settings["daily_goal"]
        cv.put(y, x, "Today      ", t.dim)
        widgets.progress(cv, y, x + 11, 24, min(1.0, mins / goal), t.ok if mins >= goal else t.accent, t.faint)
        cv.put(y, x + 37, f"{mins:.0f} / {goal} min", t.text)
        y += 1
        cv.segments(y, x, [("Course     ", t.dim),
                           (f"{course.passed_count(st)}/{len(course.LESSONS)} lessons passed · "
                            f"{t.g.star_on} {course.stars_total(st)}/{3 * len(course.LESSONS)}", t.text)])
        y += 2

        days = st.daily_minutes(14)
        cv.put(y, x, "Last 14 days (minutes)", t.dim)
        bars = widgets.vbars([m for _, m in days], 3, t.ascii)
        for r, row in enumerate(bars):
            cv.put(y + 1 + r, x + 2, " ".join(row), t.accent)
        cv.put(y + 4, x + 2, " ".join("MTWTFSS"[d.weekday()] for d, _ in days), t.faint)
        top = max(m for _, m in days)
        cv.put(y + 2, x + 32, f"max {top:.1f} min" if top < 10 else f"max {top:.0f} min", t.faint)
        y += 6

        practice = [h for h in st.history(this_layout=True) if h["mode"] in ("lesson", "smart", "text") and not h.get("partial")][-48:]
        if practice and y + 2 < cv.h - 1:
            wpms = [h["wpm"] for h in practice]
            accs = [h["acc"] for h in practice]
            cv.put(y, x, f"Speed — last {len(practice)} sessions (wpm)", t.dim)
            cv.put(y + 1, x + 2, widgets.sparkline(wpms, t.ascii), t.accent)
            cv.put(y + 1, x + 4 + len(wpms), f"now {wpms[-1]:.0f} · avg {sum(wpms) / len(wpms):.0f} · best {max(wpms):.0f}", t.text)
            y += 3
            if y + 1 < cv.h - 1:
                cv.put(y, x, "Accuracy (%)", t.dim)
                cv.put(y + 1, x + 2, widgets.sparkline(accs, t.ascii), t.ok)
                cv.put(y + 1, x + 4 + len(accs), f"avg {sum(accs) / len(accs):.1f} · last 10 {sum(accs[-10:]) / len(accs[-10:]):.1f}", t.text)
                y += 3
        tests = st.history("test", complete_only=True, this_layout=True)
        if tests and y + 1 < cv.h - 1:
            vals = [h["wpm"] for h in tests[-48:]]
            cv.put(y, x, f"Speed tests ({len(tests)})", t.dim)
            cv.put(y + 1, x + 2, widgets.sparkline(vals, t.ascii), t.accent)
            cv.put(y + 1, x + 4 + len(vals), f"last {vals[-1]:.0f} · first {tests[0]['wpm']:.0f} · best {max(h['wpm'] for h in tests):.0f} wpm", t.text)

    def _keys(self, cv, x: int, width: int, metric: str) -> None:
        t, st = self.theme, self.store
        keys = st.keys
        y = 2
        heat = analysis.heat_levels(keys, metric)
        if not heat:
            cv.put(y, x, "Not enough data yet — each key needs a few dozen presses.", t.dim)
            return
        what = "mistake rate" if metric == "errors" else "time to press (compared to your median)"
        cv.put(y, x, f"Per key: {what}", t.dim)
        size = kb.fit(cv.w - 2, cv.h - 13, ascii=t.ascii)
        if size:
            unit, tall = size
            kw, kh = kb.dims(unit, tall, t.ascii)
            kb.draw(cv, y + 2, (cv.w - kw) // 2, unit, tall, heat=heat)
            y += 3 + kh
        if t.ascii:
            legend = [("good  ", t.dim), ("  .  :  *  #", t.bold), ("  needs work", t.dim)]
        else:
            legend = [("good ", t.dim)] + [("  ", t.heat(i)) for i in range(5)] + [
                (" needs work", t.dim), ("     ", 0), ("  ", t.key_off), (" not enough data", t.dim)]
        cv.center_segments(y, legend)
        y += 2

        rows = analysis.ranked(keys, metric, 8)
        title = "Most mistakes" if metric == "errors" else "Slowest keys"
        cv.put(y, x, title, t.dim)
        line = "   ".join(f"{analysis.char_name(c)} {e:.0%}" if metric == "errors" else f"{analysis.char_name(c)} {ms:.0f} ms"
                          for c, e, ms, _ in rows)
        cv.put(y, x + 16, line[: width - 16], t.text)
        y += 1
        if metric == "errors":
            conf = analysis.top_confusions(st.confusions, 5)
            if conf:
                cv.put(y, x, "Mix-ups", t.dim)
                cv.put(y, x + 16, "   ".join(f"{analysis.char_name(w)} for {analysis.char_name(e)} {n}×" for e, w, n in conf)[: width - 16], t.text)
                y += 1
        cv.put(y + 1, x, "Smart practice drills exactly these keys.", t.faint)

    def on_key(self, key: str) -> None:
        if key in ("<right>", "<tab>", "l"):
            self.page = (self.page + 1) % len(PAGES)
        elif key in ("<left>", "<btab>", "h"):
            self.page = (self.page - 1) % len(PAGES)
        elif key in ("<esc>", "q"):
            self.app.pop()
