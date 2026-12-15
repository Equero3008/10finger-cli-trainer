"""Text practice: built-in texts, clipboard and files."""
from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from .. import corpus, flows, layout, texts
from . import actions
from .app import Screen


class TextsScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.sel = 0

    def _items(self) -> List[Tuple[str, str, str]]:
        items = [(f"src:{sid}", title, desc) for sid, (title, _, desc) in corpus.SOURCES.items()
                 if sum(set(line) <= layout.TYPEABLE for line in corpus.lines(sid)) >= 5]
        items.append(("clip", "Clipboard", "type what you just copied (⌘C), part by part"))
        items.append(("file", "Open file…", ".txt or .md — continues where you stopped"))
        for path, frac in flows.recent_files(self.store):
            items.append((f"recent:{path}", Path(path).name, f"{frac:.0%} done · {Path(path).parent}"))
        return items

    def draw(self, cv) -> None:
        t = self.theme
        width = min(cv.w - 4, 84)
        x = (cv.w - width) // 2
        cv.put(0, x, "Text practice", t.bold)
        items = self._items()
        self.sel = min(self.sel, len(items) - 1)
        y = 2
        for i, (key, label, desc) in enumerate(items):
            if key.startswith("recent:") and not items[i - 1][0].startswith("recent:"):
                y += 1
                cv.put(y, x + 2, "Recent files", t.dim)
                y += 1
            selected = i == self.sel
            cv.put(y, x, t.g.marker if selected else " ", t.accent_b)
            cv.put(y, x + 2, f" {label[:22]:<22}", t.sel if selected else t.text)
            cv.put(y, x + 27, desc[: width - 27], t.text if selected else t.dim)
            y += 1
        cv.put(cv.h - 1, x, "↑↓ choose · Enter start · Esc back", t.faint)

    def on_key(self, key: str) -> None:
        items = self._items()
        if key in ("<up>", "k"):
            self.sel = (self.sel - 1) % len(items)
        elif key in ("<down>", "j", "<tab>"):
            self.sel = (self.sel + 1) % len(items)
        elif key in ("<enter>", " ", "<right>"):
            kind = items[self.sel][0]
            if kind.startswith("src:"):
                actions.start(self.app, flows.source_run(self.store, kind[4:]))
            elif kind == "clip":
                actions.start(self.app, flows.clipboard_run(self.store))
            elif kind == "file":
                self.app.push(PathScreen(self.app))
            elif kind.startswith("recent:"):
                actions.start(self.app, flows.file_run(self.store, kind[7:]))
        elif key in ("<esc>", "q", "<left>"):
            self.app.pop()


class PathScreen(Screen):
    """A one-line text field for a file path (drag & drop from Finder works)."""

    def __init__(self, app):
        super().__init__(app)
        self.value = ""
        self.error = ""

    def draw(self, cv) -> None:
        t = self.theme
        width = min(cv.w - 4, 84)
        x = (cv.w - width) // 2
        y = cv.h // 2 - 3
        cv.put(y, x, "Open a text file", t.bold)
        cv.put(y + 1, x, "Type or paste a path, or drag a file from Finder into this window.", t.dim)
        shown = self.value[-(width - 4):]
        cv.fill(y + 3, x, width, t.bar)
        cv.put(y + 3, x + 1, f"{t.g.prompt} " + shown, t.bar)
        cv.put(y + 3, x + 3 + len(shown), " ", t.cursor)
        if self.error:
            cv.put(y + 5, x, self.error[:width], t.bad)
        cv.put(cv.h - 1, x, "Enter open · Esc back", t.faint)

    def on_key(self, key: str) -> None:
        if key == "<esc>":
            self.app.pop()
        elif key == "<bs>":
            self.value = self.value[:-1]
        elif key == "<enter>":
            if not self.value.strip():
                return
            run = flows.file_run(self.store, texts.clean_path(self.value))
            if isinstance(run, str):
                self.error = run
            else:
                actions.start(self.app, run, replace=True)
        elif len(key) == 1 and key.isprintable():
            self.value += key
            self.error = ""
