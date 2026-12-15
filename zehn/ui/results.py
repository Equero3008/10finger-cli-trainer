"""After a session: numbers, stars, trouble keys and what to do next."""
from __future__ import annotations

from .. import analysis, course
from ..engine import Session
from ..flows import Run
from . import actions, widgets
from .app import Screen


class ResultsScreen(Screen):
    timeout = 5000

    def __init__(self, app, run: Run, session: Session):
        super().__init__(app)
        self.run = run
        self.sum = session.summary()
        self.grade = None
        if run.lesson:
            self.grade = course.grade(run.lesson, self.sum["wpm"], self.sum["acc"],
                                      app.settings.get("difficulty", "normal"))
        self.info = self.store.record(self.sum, run.mode, run.ref, run.title,
                                      stars=self.grade.stars if self.grade else None)
        if run.after:
            run.after(self.sum)
        self.missed, self.slow = analysis.session_trouble(self.sum)
        conf = analysis.top_confusions(self.sum["confusions"], 3)
        self.mixups = [(e, w, n) for e, w, n in conf]

    def _next_lesson(self):
        lesson = self.run.lesson
        if lesson and lesson.index < len(course.LESSONS):
            return course.LESSONS[lesson.index]
        return None

    def draw(self, cv) -> None:
        t, s = self.theme, self.sum
        width = min(cv.w - 4, 72)
        x = (cv.w - width) // 2
        y = 1 if cv.h < 26 else 2
        cv.center(y, self.run.title, t.bold)
        y += 2

        big = widgets.big(f"{s['wpm']:.0f}", t.ascii)
        bx = x + 6
        for i, line in enumerate(big):
            cv.put(y + i, bx, line, t.accent_b)
        cv.put(y + 2, bx + len(big[0]) + 2, "wpm", t.dim)
        acc_attr = t.ok_b if s["acc"] >= 97 else (t.text if s["acc"] >= 94 else t.bad_b)
        sx = x + width // 2
        for i, (label, value, attr) in enumerate((
                ("accuracy", f"{s['acc']:.1f} %", acc_attr),
                ("time", widgets.fmt_secs(s["secs"]), t.text),
                ("keys/min", f"{s['cpm']}", t.text))):
            cv.put(y + i, sx, f"{label:<10}", t.dim)
            cv.put(y + i, sx + 10, value, attr)
        y += 4

        if self.grade:
            g = self.grade
            verdict = ("Passed" if g.passed else "Not yet")
            if self.info.get("stars_before") is not None and g.stars > self.info["stars_before"] and g.stars > 0:
                verdict += " — new star!"
            elif self.info.get("new_best"):
                verdict += " — personal best"
            cv.center_segments(y, widgets.star_segments(t, g.stars, " ") +
                               [("   ", 0), (verdict, t.ok_b if g.passed else t.warn)])
            y += 1
            (a1, w1), (a2, w2), _ = g.goals
            s1 = t.g.star_on
            cv.center(y, f"{s1} {a1:.0f} % · {w1} wpm     {s1 * 2} {a2:.0f} % · {w2} wpm", t.faint)
            y += 1
            cv.center(y, g.message, t.text)
        else:
            prev = self.info.get("prev_best")
            if prev is None:
                line = "First result here — this is your baseline."
            elif self.info.get("new_best"):
                line = f"New personal best (before: {prev:.0f} wpm)"
            else:
                line = f"Personal best: {prev:.0f} wpm"
            cv.center(y, line, t.ok_b if self.info.get("new_best") else t.dim)
            if self.run.mode == "test":
                tests = self.store.history("test", complete_only=True, this_layout=True)
                spark = widgets.sparkline([h["wpm"] for h in tests[-30:]], t.ascii)
                if len(tests) > 1:
                    cv.center(y + 1, f"trend  {spark}", t.accent)
            y += 1
        y += 2

        rows = []
        if self.missed:
            rows.append(("Mistakes", "   ".join(f"{analysis.char_name(c)} {n}×" for c, n in self.missed)))
        if self.slow:
            rows.append(("Slowest", "   ".join(f"{analysis.char_name(c)} {ms:.0f} ms" for c, ms in self.slow)))
        if self.mixups:
            rows.append(("Mix-ups", "   ".join(f"{analysis.char_name(w)} instead of {analysis.char_name(e)}"
                                               + (f" {n}×" if n > 1 else "") for e, w, n in self.mixups)))
        for label, value in rows:
            if y >= cv.h - 3:
                break
            cv.put(y, x + 2, f"{label:<10}", t.dim)
            cv.put(y, x + 12, value[: width - 12], t.text)
            y += 1

        cv.center_segments(cv.h - 2, self._actions_segments())

    def _actions_segments(self) -> list:
        t = self.theme
        segs = []
        if self.grade:
            nxt = self._next_lesson()
            if self.grade.passed and nxt:
                segs += [("Enter", t.accent_b), (" next lesson   ", t.dim)]
            elif not self.grade.passed:
                segs += [("Enter", t.accent_b), (" try again   ", t.dim)]
            segs += [("r", t.accent_b), (" repeat   ", t.dim)]
        else:
            segs += [("Enter", t.accent_b), (f" {self.run.again_label}   ", t.dim)]
        segs += [("Esc", t.accent_b), (" menu", t.dim)]
        return segs

    def on_key(self, key: str) -> None:
        app = self.app
        if key == "<enter>":
            if self.grade and self.grade.passed:
                nxt = self._next_lesson()
                if nxt:
                    actions.open_lesson(app, nxt, replace=True)
                else:
                    app.pop()
            elif self.run.again:
                actions.start(app, self.run.again(), replace=True)
        elif key == "r" and self.run.again:
            actions.start(app, self.run.again(), replace=True)
        elif key in ("<esc>", "q"):
            app.pop()
