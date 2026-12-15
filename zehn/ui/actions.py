"""Navigation helpers shared by screens and the command line."""
from __future__ import annotations

from typing import Union

from .. import course, flows


def start(app, run: Union[flows.Run, str], replace: bool = False) -> bool:
    """Open the typing screen for a run, or show its error message."""
    if isinstance(run, str):
        app.toast(run, error=True, secs=5)
        return False
    from .typing import TypingScreen
    screen = TypingScreen(app, run)
    app.replace(screen) if replace else app.push(screen)
    return True


def open_lesson(app, lesson: course.Lesson, replace: bool = False) -> None:
    from .lessons import IntroScreen
    screen = IntroScreen(app, lesson)
    app.replace(screen) if replace else app.push(screen)


def continue_course(app) -> None:
    lesson = course.current(app.store)
    if lesson is None:
        app.toast("Course complete! Keep going with Smart practice and texts.")
        return
    open_lesson(app, lesson)
