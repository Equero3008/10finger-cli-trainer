"""Plain-text summaries for `zehn stats` and `zehn lessons`."""
from __future__ import annotations

import datetime as dt

from . import analysis, course


def fmt_duration(secs: float) -> str:
    mins = int(secs // 60)
    if mins >= 60:
        return f"{mins // 60} h {mins % 60:02d} min"
    if mins:
        return f"{mins} min"
    return f"{int(secs)} s"


def plural(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


def stats_text(store) -> str:
    s = store.settings
    hist = store.history()
    lines = [f"zehn · progress file {store.path}", ""]
    lines.append(f"Practice    {fmt_duration(store.total_secs())} in {plural(len(hist), 'session')} · "
                 f"streak {plural(store.streak(), 'day')} · today {store.minutes_today():.0f}/{s['daily_goal']} min")
    cur = course.current(store)
    nxt = f"next: {cur.index}. {cur.title}" if cur else "complete"
    lines.append(f"Course      {course.passed_count(store)}/{len(course.LESSONS)} lessons passed · "
                 f"★ {course.stars_total(store)}/{3 * len(course.LESSONS)} · {nxt}")
    tests = store.history("test", complete_only=True, this_layout=True)
    if tests:
        lines.append(f"Speed test  last {tests[-1]['wpm']:.0f} wpm · first {tests[0]['wpm']:.0f} · "
                     f"best {max(t['wpm'] for t in tests):.0f} ({len(tests)} tests)")
    weak = analysis.ranked(store.keys, "errors", 6)
    if weak:
        lines.append("Most errors " + "  ".join(f"{analysis.char_name(c)} {e:.0%}" for c, e, _, _ in weak))
    slow = analysis.ranked(store.keys, "speed", 6)
    if slow:
        lines.append("Slowest     " + "  ".join(f"{analysis.char_name(c)} {ms:.0f}ms" for c, _, ms, _ in slow))
    if hist:
        lines += ["", "Recent sessions"]
        for h in hist[-8:]:
            when = dt.datetime.fromtimestamp(h["ts"]).strftime("%d.%m. %H:%M")
            flag = " (stopped)" if h.get("partial") else ""
            lines.append(f"  {when}  {h.get('title', h['mode'])[:38]:<38} {h['wpm']:5.1f} wpm  {h['acc']:5.1f} %{flag}")
    return "\n".join(lines)


def lessons_text(store) -> str:
    lines = []
    for stage in course.STAGES:
        lines.append(stage)
        for lesson in course.by_stage(stage):
            rec = store.lesson_record(lesson.key)
            st = int(rec.get("stars", 0))
            stars = "★" * st + "☆" * (3 - st)
            best = f"{rec['best_wpm']:.0f} wpm {rec['best_acc']:.0f} %" if rec else ""
            lines.append(f"  {lesson.index:>2}. {lesson.title:<38} {stars}  {best}")
        lines.append("")
    return "\n".join(lines).rstrip()
