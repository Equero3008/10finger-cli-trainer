"""Technique guide: posture, rules, a retraining plan and the Mac specials."""
from __future__ import annotations

from . import keyboard as kb
from .app import Screen
from .canvas import wrap

PAGES = [
    ("Home position", [
        ("p", "Sit upright with relaxed shoulders. Forearms roughly level with the keyboard, wrists "
              "floating instead of pressing on the palm rest."),
        ("p", "Left fingers rest on A S D F, right fingers on J K L Ö. The bumps on F and J let you find "
              "this position without looking. Thumbs hover over the space bar."),
        ("p", "Every key belongs to exactly one finger — the colours below. A finger reaches from its "
              "home key and returns right after the stroke."),
        ("kbd", ""),
    ]),
    ("The rules", [
        ("li", "Don't look at your hands. Look at the screen; the on-screen keyboard is your map. Not "
               "looking is what forces the new motions into memory."),
        ("li", "Accuracy before speed. Aim for 96 % or better. When mistakes pile up, slow down until "
               "they disappear — speed follows by itself."),
        ("li", "Shift with the opposite hand: letters on the left half get the right Shift, letters on the "
               "right half the left Shift. ⌥ works the same way."),
        ("li", "Keep an even rhythm, like a metronome. Slow down for hard keys instead of rushing the easy ones."),
        ("li", "Strike lightly with curved fingers and go back to the home row after every key."),
    ]),
    ("Retraining an old habit", [
        ("p", "You already type, so the old pattern is fast and automatic — and it takes over whenever "
              "you're in a hurry. That's normal. Plan for it:"),
        ("li", "Expect a dip. For the first weeks you'll be slower than with your old technique. With daily "
               "practice you usually catch up within a few weeks, and the new technique keeps improving "
               "where the old one had plateaued."),
        ("li", "Short and often beats long and rare: 2–4 sessions of 5–10 minutes a day (lecture breaks, "
               "the train), about 15–20 minutes in total."),
        ("li", "Go through the course in order. Move on at ★★; repeat ★ lessons once more if they felt shaky."),
        ("li", "Once all letters are learned, use the new technique for low-stakes typing (chats, notes). "
               "After the capitals stage, switch completely: every quick message typed the old way "
               "rebuilds the old habit."),
        ("li", "Take the speed test once a week to see the trend. Smart practice takes care of the keys "
               "that keep tripping you up."),
    ]),
    ("Mac DE-ISO specials", [
        ("p", "Characters on the ⌥ (Option) layer — hold ⌥ with the thumb of the other hand:"),
        ("table", [("@", "⌥ L"), ("€", "⌥ E"), ("[  ]", "⌥ 5   ⌥ 6"), ("{  }", "⌥ 8   ⌥ 9"),
                   ("|", "⌥ 7"), ("\\", "⌥ ⇧ 7"), ("~", "⌥ N")]),
        ("p", "Dead keys wait for the next key: ^ (left of 1), ´ and ` (left of ⌫) and ~ (⌥N). ^ then e "
              "gives ê; press Space to get the bare symbol."),
        ("p", "< and > share the extra ISO key left of Y (left pinky)."),
        ("p", "If ⌥L opens the pause menu instead of typing @, your terminal treats ⌥ as Meta. zehn "
              "translates the common cases, but you can switch it off: Terminal → Settings → Profiles → "
              "Keyboard → untick 'Use Option as Meta key' (iTerm2: Profiles → Keys → Left Option: Normal)."),
    ]),
    ("How zehn works", [
        ("li", "Course: 44 short lessons. ★ = passed (accuracy and speed goal), ★★ and ★★★ = mastered. "
               "'Continue course' opens the first lesson you haven't passed."),
        ("li", "Block mode (default): a wrong key doesn't advance, so you repeat the correct motion instead "
               "of fixing text. Free mode behaves like an editor with Backspace."),
        ("li", "Smart practice finds your weakest keys (mistakes and hesitation) and builds a drill around them."),
        ("li", "Text practice: built-in texts, the clipboard (copy a paragraph from the slides, then pick "
               "Clipboard) or any .txt/.md file; zehn remembers where you stopped."),
        ("li", "In lectures: sound is off by default, Esc pauses at once, a lesson takes 1–3 minutes. "
               "Settings → Lesson length → Short for even quicker rounds."),
        ("li", "From the shell: zehn go · zehn smart · zehn test · zehn clip · zehn file notes.md · zehn stats"),
    ]),
]


class GuideScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.page = 0

    def draw(self, cv) -> None:
        t = self.theme
        width = min(cv.w - 4, 80)
        x = (cv.w - width) // 2
        title, blocks = PAGES[self.page]
        cv.put(0, x, "Technique guide", t.dim)
        dots = " ".join("●" if i == self.page else "○" for i in range(len(PAGES)))
        cv.put(0, x + width - len(dots), dots, t.accent)
        cv.put(2, x, title, t.accent_b)
        y = 4
        for kind, content in blocks:
            if y >= cv.h - 2:
                break
            if kind == "p":
                for line in wrap(content, width):
                    cv.put(y, x, line, t.text)
                    y += 1
                y += 1
            elif kind == "li":
                lines = wrap(content, width - 3)
                cv.put(y, x, "•", t.accent_b)
                for line in lines:
                    cv.put(y, x + 3, line, t.text)
                    y += 1
                y += 1
            elif kind == "table":
                for sym, keys in content:
                    cv.put(y, x + 3, f"{sym:<6}", t.bold)
                    cv.put(y, x + 10, keys, t.accent)
                    y += 1
                y += 1
            elif kind == "kbd":
                size = kb.fit(cv.w - 2, cv.h - y - 4)
                if size:
                    unit, tall = size
                    kw, kh = kb.dims(unit, tall)
                    kb.draw(cv, y, (cv.w - kw) // 2, unit, tall,
                            targets={"a", "s", "d", "f", "j", "k", "l", "ö"})
                    y += kh + 1
                    cv.center_segments(y, kb.legend(t))
                    y += 2
        cv.put(cv.h - 1, x, f"{self.page + 1}/{len(PAGES)} · ← → page · Esc back", t.faint)

    def on_key(self, key: str) -> None:
        if key in ("<right>", " ", "<enter>", "l", "<tab>"):
            if self.page < len(PAGES) - 1:
                self.page += 1
            elif key in ("<enter>", " "):
                self.app.pop()
        elif key in ("<left>", "h", "<btab>"):
            self.page = max(0, self.page - 1)
        elif key in ("<esc>", "q"):
            self.app.pop()
