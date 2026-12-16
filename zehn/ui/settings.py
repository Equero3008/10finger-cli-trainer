"""Settings: each row cycles through its choices and saves immediately."""
from __future__ import annotations

from .. import course, layout
from .app import Screen
from .theme import Theme

OPTIONS = [
    ("layout", "Keyboard layout",
     [(lid, lay.short) for lid, lay in layout.LAYOUTS.items()],
     {lid: f"{lay.name}. Switches the course, the on-screen keyboard and the finger hints."
      for lid, lay in layout.LAYOUTS.items()}),
    ("design", "Design",
     [("ascii", "ASCII"), ("classic", "Colour")],
     {"classic": "Finger-coloured key caps and block graphics.",
      "ascii": "Plain ASCII art: boxed keys, one accent colour, red only for mistakes."}),
    ("language", "Practice language",
     [("de", "Deutsch"), ("en", "English"), ("mix", "Mixed")],
     {"de": "German words and sentences in lessons.",
      "en": "English words and sentences (umlaut lessons still use German words).",
      "mix": "Both languages mixed."}),
    ("error_mode", "Mistakes",
     [("block", "Block"), ("free", "Free")],
     {"block": "A wrong key doesn't advance: repeat the right motion instead of fixing text. Best for retraining.",
      "free": "Mistakes advance like in an editor; fix them with Backspace."}),
    ("length", "Lesson length",
     [("short", "Short"), ("normal", "Normal"), ("long", "Long")],
     {"short": "About 130 characters, 1–2 minutes. Good for lecture breaks.",
      "normal": "About 230 characters, 2–3 minutes.",
      "long": "About 400 characters, 4–5 minutes."}),
    ("difficulty", "Goals",
     [("relaxed", "Relaxed"), ("normal", "Normal"), ("ambitious", "Ambitious")],
     {"relaxed": "Speed goals ×0.75, first star at 93 % accuracy.",
      "normal": "Speed goals ×1.0, first star at 95 % accuracy.",
      "ambitious": "Speed goals ×1.3, first star at 96.5 % accuracy."}),
    ("keyboard", "On-screen keyboard",
     [("always", "Always"), ("hesitate", "When stuck"), ("never", "Hidden")],
     {"always": "Always visible. Use this while learning new keys.",
      "hesitate": "Appears after 2 seconds without a key, or right after a mistake. Trains recall.",
      "never": "Hidden; appears only after three mistakes in a row."}),
    ("finger_hint", "Finger hints",
     [(True, "On"), (False, "Off")],
     {True: "Show which finger and which direction above the keyboard.",
      False: "No finger hint line."}),
    ("daily_goal", "Daily goal",
     [(5, "5 min"), (10, "10 min"), (15, "15 min"), (20, "20 min"), (30, "30 min")],
     "Minutes per day. 15–20 minutes, split into short sessions, works well."),
    ("test_seconds", "Speed test",
     [(30, "30 s"), (60, "60 s"), (120, "2 min")],
     "Length of the speed test."),
    ("bell", "Sound on mistakes",
     [(False, "Off"), (True, "On")],
     "Terminal bell on every mistake. Keep it off in lectures."),
]


class SettingsScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.sel = 0

    def _cycle(self, d: int) -> None:
        key, _, choices, _ = OPTIONS[self.sel]
        values = [v for v, _ in choices]
        cur = self.store.settings.get(key)
        i = values.index(cur) if cur in values else 0
        self.store.set_setting(key, values[(i + d) % len(values)])
        if key == "layout":
            course.use(self.store.settings["layout"])
        if key == "design":
            self.app.theme = Theme(self.store.settings["design"])

    def draw(self, cv) -> None:
        t = self.theme
        width = min(cv.w - 4, 80)
        x = (cv.w - width) // 2
        cv.put(0, x, "Settings", t.bold)
        y = 2
        for i, (key, label, choices, desc) in enumerate(OPTIONS):
            cur = self.store.settings.get(key)
            shown = next((n for v, n in choices if v == cur), str(cur))
            selected = i == self.sel
            cv.put(y, x, t.g.marker if selected else " ", t.accent_b)
            cv.put(y, x + 2, f"{label:<20}", t.bold if selected else t.text)
            value = f"{t.g.left} {shown} {t.g.right}" if selected else f"  {shown}  "
            cv.put(y, x + 23, f"{value:<14}", t.sel if selected else t.accent)
            y += 1
        y += 1
        key, _, choices, desc = OPTIONS[self.sel]
        text = desc.get(self.store.settings.get(key), "") if isinstance(desc, dict) else desc
        cv.put(y, x + 2, text[: width - 2], t.dim)
        cv.put(y + 2, x + 2, f"Progress file: {self.store.path}"[: width - 2], t.faint)
        cv.put(cv.h - 1, x, "↑↓ choose · ← → / Enter change · Esc back", t.faint)

    def on_key(self, key: str) -> None:
        if key in ("<up>", "k"):
            self.sel = (self.sel - 1) % len(OPTIONS)
        elif key in ("<down>", "j", "<tab>"):
            self.sel = (self.sel + 1) % len(OPTIONS)
        elif key in ("<right>", "<enter>", " ", "l"):
            self._cycle(1)
        elif key in ("<left>", "h"):
            self._cycle(-1)
        elif key in ("<esc>", "q"):
            self.app.pop()
