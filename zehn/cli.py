"""Command line entry point."""
from __future__ import annotations

import argparse
import curses
import locale
import os
import sys
from pathlib import Path
from typing import Callable, List, Optional

from . import __version__, course, flows, layout, report
from .storage import Store, default_path


def _utf8_locale() -> None:
    """curses needs a UTF-8 locale for ä ö ü ß and the box-drawing characters."""
    for name in ("", "de_DE.UTF-8", "en_US.UTF-8", "C.UTF-8"):
        try:
            got = locale.setlocale(locale.LC_ALL, name)
        except locale.Error:
            continue
        if "utf" in got.lower().replace("-", ""):
            return


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="zehn",
        description="10-finger touch-typing trainer for the terminal "
                    "(Apple German ISO, German PC and US keyboard layouts).",
        epilog="Without a command zehn opens its menu.")
    p.add_argument("--data", type=Path, metavar="FILE",
                   help=f"progress file (default: {default_path()})")
    p.add_argument("--layout", choices=sorted(layout.LAYOUTS), metavar="LAYOUT",
                   help="switch the keyboard layout and remember it: " + ", ".join(
                       f"{lid} ({lay.name})" for lid, lay in layout.LAYOUTS.items()))
    p.add_argument("--design", choices=("ascii", "classic"),
                   help="switch the look and remember it: ascii (plain ASCII art, default) or classic (finger colours)")
    p.add_argument("--version", action="version", version=f"zehn {__version__}")
    sub = p.add_subparsers(dest="cmd", metavar="command")
    sub.add_parser("go", help="open the next course lesson")
    lp = sub.add_parser("lesson", help="open lesson N")
    lp.add_argument("n", type=int)
    sub.add_parser("smart", help="practise your weakest keys")
    tp = sub.add_parser("test", help="speed test")
    tp.add_argument("seconds", type=int, nargs="?", help="duration (default from settings)")
    sub.add_parser("clip", help="type the text on the clipboard")
    fp = sub.add_parser("file", help="type a text file, part by part")
    fp.add_argument("path", type=Path)
    sub.add_parser("stats", help="print a progress summary")
    sub.add_parser("lessons", help="print the course with your stars")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    store = Store(args.data or default_path())
    if args.layout:
        store.set_setting("layout", args.layout)
    if args.design:
        store.set_setting("design", args.design)
    course.use(store.layout_id)

    if args.cmd == "stats":
        print(report.stats_text(store))
        return 0
    if args.cmd == "lessons":
        print(report.lessons_text(store))
        return 0
    if args.cmd == "lesson" and not 1 <= args.n <= len(course.LESSONS):
        print(f"zehn: there are lessons 1 to {len(course.LESSONS)}", file=sys.stderr)
        return 2
    if args.cmd == "file":
        run = flows.file_run(store, args.path)
        if isinstance(run, str):
            print(f"zehn: {run}", file=sys.stderr)
            return 1
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("zehn: needs an interactive terminal", file=sys.stderr)
        return 1

    from .ui import actions
    from .ui.app import run as run_ui

    start: Optional[Callable] = None
    if args.cmd == "go":
        start = actions.continue_course
    elif args.cmd == "lesson":
        start = lambda app: actions.open_lesson(app, course.LESSONS[args.n - 1])  # noqa: E731
    elif args.cmd == "smart":
        start = lambda app: actions.start(app, flows.smart_run(store))  # noqa: E731
    elif args.cmd == "test":
        start = lambda app: actions.start(app, flows.test_run(store, args.seconds))  # noqa: E731
    elif args.cmd == "clip":
        start = lambda app: actions.start(app, flows.clipboard_run(store))  # noqa: E731
    elif args.cmd == "file":
        start = lambda app: actions.start(app, run)  # noqa: E731

    _utf8_locale()
    os.environ.setdefault("ESCDELAY", "25")
    try:
        curses.wrapper(run_ui, store, start)
    except KeyboardInterrupt:
        pass
    return 0
