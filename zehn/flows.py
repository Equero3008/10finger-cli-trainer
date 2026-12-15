"""Build practice runs (text + what to do with the result) for the UI."""
from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, FrozenSet, Optional, Tuple, Union

from . import analysis, corpus, course, layout, texts
from .generator import Generator

LENGTHS = {"short": 130, "normal": 230, "long": 400}


@dataclass
class Run:
    mode: str                     # lesson | smart | test | text
    title: str
    text: str
    ref: str = ""                 # lesson key, source id or file path
    lesson: Optional[course.Lesson] = None
    time_limit: Optional[float] = None
    keys: Optional[FrozenSet[str]] = None   # learned characters (others dimmed)
    focus: Tuple[str, ...] = ()
    after: Optional[Callable[[dict], None]] = None   # called with the summary when completed
    again: Optional[Callable[[], Union["Run", str]]] = None
    again_label: str = "again"


def _gen(store) -> Generator:
    seed = os.environ.get("ZEHN_SEED")  # reproducible texts for tests
    return Generator(store.settings.get("language", "de"), int(seed) if seed else None)


def _length(store) -> int:
    return LENGTHS.get(store.settings.get("length", "normal"), LENGTHS["normal"])


def lesson_run(store, lesson: course.Lesson) -> Run:
    n = _length(store)
    if lesson.kind in ("text", "code"):
        n = int(n * 1.3)
    text = _gen(store).lesson_text(lesson, n)
    return Run("lesson", lesson.label, text, ref=lesson.key, lesson=lesson,
               keys=lesson.chars if lesson.kind in ("new", "review") else None,
               focus=tuple(lesson.new), again=lambda: lesson_run(store, lesson), again_label="repeat")


SMART_LOCKED = "Smart practice uses the keys you've learned: finish lesson 1 first."


def smart_run(store) -> Union[Run, str]:
    last = course.covered(store)
    if last is None:
        return SMART_LOCKED
    chars = last.chars
    weak = analysis.weak_keys(store.keys, chars)
    text = _gen(store).smart_text(chars, weak, _length(store))
    return Run("smart", "Smart practice", text, ref="smart", keys=chars, focus=tuple(weak),
               again=lambda: smart_run(store), again_label="new round")


def test_run(store, seconds: Optional[int] = None) -> Run:
    secs = int(seconds or store.settings.get("test_seconds", 60))
    text = _gen(store).test_text(max(600, secs * 25))
    return Run("test", f"Speed test · {secs} s", text, ref=f"test{secs}", time_limit=float(secs),
               again=lambda: test_run(store, secs), again_label="retry")


def source_run(store, source: str) -> Run:
    title = corpus.SOURCES[source][0]
    text = _gen(store).lines((source,), layout.TYPEABLE, int(_length(store) * 1.3))
    return Run("text", title, text, ref=source, again=lambda: source_run(store, source),
               again_label="more")


def clipboard_run(store) -> Union[Run, str]:
    try:
        text = texts.clipboard()
    except texts.TextError as exc:
        return str(exc)
    return _chunk_run(store, "Clipboard", "clipboard", text, 0, None)


def file_run(store, path) -> Union[Run, str]:
    try:
        text, key = texts.load_file(path)
    except (texts.TextError, OSError) as exc:
        return str(exc)
    rec = store.data["files"].get(key) or {}
    offset = int(rec.get("offset", 0))

    def bookmark(end: int) -> Callable[[dict], None]:
        def save(_summary: dict) -> None:
            store.data["files"][key] = {"offset": end if end < len(text) else 0,
                                        "length": len(text), "ts": int(time.time())}
            store.save()
        return save

    return _chunk_run(store, Path(key).name, key, text, offset, bookmark)


def _chunk_run(store, name: str, ref: str, text: str, offset: int,
               bookmark: Optional[Callable[[int], Callable[[dict], None]]]) -> Run:
    piece, end = texts.chunk(text, offset, int(_length(store) * 1.6))
    start = offset if offset < len(text) else 0
    run = Run("text", f"{name} · {start / len(text):.0%}", piece, ref=ref,
              after=bookmark(end) if bookmark else None, again_label="next part")
    run.again = lambda: _chunk_run(store, name, ref, text, end if end < len(text) else 0, bookmark)
    return run


def recent_files(store, n: int = 4):
    """[(path, fraction done)] most recent first, only files that still exist."""
    rows = sorted(store.data["files"].items(), key=lambda kv: -kv[1].get("ts", 0))
    out = []
    for path, rec in rows:
        if Path(path).is_file():
            length = rec.get("length") or 1
            out.append((path, min(1.0, rec.get("offset", 0) / length)))
        if len(out) >= n:
            break
    return out
