"""Course overview and the lesson intro screen."""
from __future__ import annotations

from typing import List, Tuple

from .. import course, flows, layout
from . import actions, keyboard as kb, widgets
from .app import Screen
from .canvas import wrap


def key_lines(theme, lesson: course.Lesson, max_lines: int = 4) -> List[list]:
    """One line per new key: cap, finger, reach, modifiers."""
    new = list(lesson.new)
    if not new:
        return []
    if len(new) > max_lines:  # capitals lessons: one summary line
        st = layout.stroke(new[0])
        mods = st.modifiers() if st else []
        side = layout.modifier_text(mods[0]) if mods else ("", "")
        return [[(f" {' '.join(new)} ", theme.key(st.finger, "target") if st else theme.text)],
                [("hold ", theme.dim), (side[0], theme.accent_b), (f" with the {side[1]}, type the letter "
                                                                    "with its usual finger", theme.dim)]]
    out = []
    for ch in new:
        st = layout.stroke(ch)
        if st is None:
            continue
        segs = [(f" {ch} ", theme.key(st.finger, "target")), ("  ", 0),
                (layout.FINGER_NAME[st.finger], theme.finger_fg(st.finger))]
        r = layout.reach(st)
        if r:
            segs.append((f" · {r}", theme.dim))
        for m in st.modifiers():
            sym, who = layout.modifier_text(m)
            segs += [("  + ", theme.dim), (sym, theme.accent_b), (f" {who}", theme.dim)]
        out.append(segs)
    return out


class LessonsScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.rows: List[Tuple[str, object]] = []
        for stage in course.STAGES:
            self.rows.append(("stage", stage))
            self.rows += [("lesson", l) for l in course.by_stage(stage)]
        cur = course.current(self.store)
        target = cur or course.LESSONS[-1]
        self.sel = next(i for i, r in enumerate(self.rows) if r[1] is target)
        self.scroll = 0

    def _move(self, d: int) -> None:
        i = self.sel
        while True:
            i += d
            if i < 0 or i >= len(self.rows):
                return
            if self.rows[i][0] == "lesson":
                self.sel = i
                return

    def draw(self, cv) -> None:
        t, st = self.theme, self.store
        cur = course.current(st)
        wide = cv.w >= 104
        list_w = 66 if wide else min(cv.w - 2, 72)
        x = 1 if wide else (cv.w - list_w) // 2
        cv.put(0, x, "Lessons", t.bold)
        right = f"{course.passed_count(st)}/{len(course.LESSONS)} passed · {t.g.star_on} {course.stars_total(st)}/{3 * len(course.LESSONS)}"
        cv.put(0, x + list_w - len(right), right, t.dim)

        top, bottom = 2, cv.h - (2 if wide else 4)
        view = bottom - top
        if self.sel - self.scroll >= view - 1:
            self.scroll = self.sel - view + 2
        if self.sel - self.scroll < 1:
            self.scroll = max(0, self.sel - 1)
        self.scroll = max(0, min(self.scroll, max(0, len(self.rows) - view)))

        for i, (kind, item) in enumerate(self.rows[self.scroll:self.scroll + view]):
            y = top + i
            idx = self.scroll + i
            if kind == "stage":
                cv.put(y, x, str(item).upper(), t.accent_b)
                continue
            lesson: course.Lesson = item  # type: ignore[assignment]
            rec = st.lesson_record(lesson.key)
            stars = int(rec.get("stars", 0))
            selected = idx == self.sel
            icon, icon_attr = (t.g.done, t.ok) if stars else ((t.g.marker, t.accent_b) if lesson is cur else (" ", t.text))
            line = f" {lesson.index:>2}  {lesson.title:<36}"
            if selected:
                cv.fill(y, x, list_w, t.sel)
                cv.put(y, x + 1, icon, t.sel)
                cv.put(y, x + 2, line, t.sel)
            else:
                cv.put(y, x + 1, icon, icon_attr)
                cv.put(y, x + 2, line, t.text if stars or lesson is cur else t.dim)
            sx = x + 44
            if selected:
                cv.put(y, sx, widgets.stars_text(t, stars), t.sel)
            else:
                cv.segments(y, sx, widgets.star_segments(t, stars))
            if rec:
                info = f"{rec['best_wpm']:>3.0f} wpm {rec['best_acc']:>3.0f}%"
                cv.put(y, sx + 5, info, t.sel if selected else t.dim)

        lesson = self.rows[self.sel][1]
        if wide:
            self._detail(cv, x + list_w + 3, top, cv.w - (x + list_w + 5), lesson)
            cv.put(cv.h - 1, x, "↑↓ move · Enter open · Esc back", t.faint)
        else:
            note = wrap(lesson.note, list_w)
            cv.put(cv.h - 3, x, note[0], t.dim)
            if len(note) > 1:
                cv.put(cv.h - 2, x, note[1] + (" " + t.g.ellipsis if len(note) > 2 else ""), t.dim)
            cv.put(cv.h - 1, x, "↑↓ move · Enter open · Esc back", t.faint)

    def _detail(self, cv, x: int, y: int, w: int, lesson: course.Lesson) -> None:
        t, st = self.theme, self.store
        cv.put(y, x, lesson.stage, t.dim)
        cv.put(y + 1, x, lesson.title, t.bold)
        y += 3
        for segs in key_lines(t, lesson):
            cv.segments(y, x, segs)
            y += 1
        if lesson.new:
            y += 1
        for line in wrap(lesson.note, w):
            cv.put(y, x, line, t.text)
            y += 1
        y += 1
        g = course.goals(lesson, st.settings["difficulty"])
        s1, s2 = t.g.star_on, t.g.star_on * 2
        cv.put(y, x, f"Goal  {s1} {g[0][0]:.0f} % · {g[0][1]} wpm   {s2} {g[1][0]:.0f} % · {g[1][1]} wpm", t.dim)
        rec = st.lesson_record(lesson.key)
        if rec:
            cv.segments(y + 1, x, [("Best  ", t.dim)] + widgets.star_segments(t, rec["stars"]) +
                        [(f"  {rec['best_wpm']:.0f} wpm · {rec['best_acc']:.1f} % · {rec['attempts']}× practised", t.dim)])

    def on_key(self, key: str) -> None:
        if key in ("<up>", "k"):
            self._move(-1)
        elif key in ("<down>", "j"):
            self._move(1)
        elif key == "<pgup>":
            for _ in range(8):
                self._move(-1)
        elif key == "<pgdn>":
            for _ in range(8):
                self._move(1)
        elif key in ("<enter>", " ", "<right>"):
            actions.open_lesson(self.app, self.rows[self.sel][1])
        elif key in ("<esc>", "q", "<left>"):
            self.app.pop()


class IntroScreen(Screen):
    """What the lesson is about, which fingers, then Space/Enter to start."""

    def __init__(self, app, lesson: course.Lesson):
        super().__init__(app)
        self.lesson = lesson

    def draw(self, cv) -> None:
        t, st, lesson = self.theme, self.store, self.lesson
        width = min(cv.w - 4, 84)
        x = (cv.w - width) // 2
        cv.put(0, x, lesson.stage, t.dim)
        right = f"Lesson {lesson.index} / {len(course.LESSONS)}"
        cv.put(0, x + width - len(right), right, t.dim)

        lines: List[Tuple[list, int]] = []  # (segments, gap after)
        lines.append(([(lesson.title, t.bold)], 1))
        for segs in key_lines(t, lesson):
            lines.append((segs, 0))
        if lesson.new:
            lines[-1] = (lines[-1][0], 1)
        for line in wrap(lesson.note, width):
            lines.append(([(line, t.text)], 0))
        lines[-1] = (lines[-1][0], 1)
        g = course.goals(lesson, st.settings["difficulty"])
        goal = [("Goal  ", t.dim), (f"≥ {g[0][0]:.0f} % accuracy", t.text), ("  ·  ", t.dim),
                (f"≥ {g[0][1]} wpm", t.text), (f"     {t.g.star_on * 2} {g[1][0]:.0f} % · {g[1][1]} wpm", t.faint)]
        lines.append((goal, 0))
        rec = st.lesson_record(lesson.key)
        if rec:
            lines.append(([("Best  ", t.dim)] + widgets.star_segments(t, rec["stars"]) +
                          [(f"  {rec['best_wpm']:.0f} wpm · {rec['best_acc']:.1f} %", t.dim)], 0))
        text_h = sum(1 + gap for _, gap in lines)

        show_kb = lesson.kind in ("new", "review")
        size = kb.fit(cv.w - 2, cv.h - text_h - 6, ascii=t.ascii) if show_kb else None
        kb_h = kb.dims(*size, t.ascii)[1] + 1 if size else 0
        y = 2 + max(0, (cv.h - 4 - text_h - kb_h) // 3)
        for segs, gap in lines:
            cv.segments(y, x, segs)
            y += 1 + gap
        if size:
            unit, tall = size
            kw, kh = kb.dims(unit, tall, t.ascii)
            targets = set()
            for ch in lesson.new:
                targets |= kb.target_for(ch)[0]
            kb.draw(cv, y + 1, (cv.w - kw) // 2, unit, tall, targets=targets,
                    enabled=kb.enabled_keys(lesson.chars))

        gap = "     " if cv.w >= 70 else "  "
        cv.center_segments(cv.h - 1, [("Space", t.accent_b), (" start" + gap, t.dim), ("← →", t.accent_b),
                                      (" other lessons" + gap, t.dim), ("Esc", t.accent_b), (" back", t.dim)])

    def on_key(self, key: str) -> None:
        if key in ("<enter>", " "):
            actions.start(self.app, flows.lesson_run(self.store, self.lesson), replace=True)
        elif key == "<right>" and self.lesson.index < len(course.LESSONS):
            self.lesson = course.LESSONS[self.lesson.index]
        elif key == "<left>" and self.lesson.index > 1:
            self.lesson = course.LESSONS[self.lesson.index - 2]
        elif key in ("<esc>", "q"):
            self.app.pop()
