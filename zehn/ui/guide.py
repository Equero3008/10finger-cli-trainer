"""Technique guide: posture, rules, a retraining plan and layout specials."""
from __future__ import annotations

from .. import course, layout
from . import keyboard as kb
from .app import Screen
from .canvas import wrap

_MAC_DE = ("Mac DE-ISO specials", [
    ("p", "Characters on the ⌥ (Option) layer — hold ⌥ with the thumb of the other hand:"),
    ("table", [("@", "⌥ L"), ("€", "⌥ E"), ("[  ]", "⌥ 5   ⌥ 6"), ("{  }", "⌥ 8   ⌥ 9"),
               ("|", "⌥ 7"), ("\\", "⌥ ⇧ 7"), ("~", "⌥ N")]),
    ("p", "Dead keys wait for the next key: ^ (left of 1), ´ and ` (left of ⌫) and ~ (⌥N). ^ then e "
          "gives ê; press Space to get the bare symbol."),
    ("p", "< and > share the extra ISO key left of Y (left pinky)."),
    ("p", "If ⌥L opens the pause menu instead of typing @, your terminal treats ⌥ as Meta. zehn "
          "translates the common cases, but you can switch it off: Terminal → Settings → Profiles → "
          "Keyboard → untick 'Use Option as Meta key' (iTerm2: Profiles → Keys → Left Option: Normal)."),
])

_PC_DE = ("German PC specials", [
    ("p", "Characters on the AltGr layer — AltGr is right of the space bar, press it with the right thumb:"),
    ("table", [("@", "AltGr Q"), ("€", "AltGr E"), ("{  [  ]  }", "AltGr 7  8  9  0"),
               ("\\", "AltGr ß"), ("|", "AltGr <"), ("~", "AltGr +"), ("²  ³", "AltGr 2  3")]),
    ("p", "Ctrl + Alt on the left works like AltGr, but the right thumb on AltGr keeps your hands "
          "on the home row."),
    ("p", "Dead keys wait for the next key: ^ (left of 1), ´ and ` (left of ⌫). ^ then e gives ê; "
          "press Space to get the bare symbol."),
    ("p", "< > | is the extra ISO key left of Y (left pinky)."),
])

_US = ("US QWERTY specials", [
    ("p", "The right pinky's home key is the semicolon. It also owns ' [ ] \\ - = and the Enter key."),
    ("table", [("! @ # $ %", "⇧ 1–5  (right Shift)"), ("^ & * ( )", "⇧ 6–0  (left Shift)"),
               ("_  +", "⇧ -   ⇧ ="), ("{  }  |", "⇧ [   ⇧ ]   ⇧ \\"), (":  \"", "⇧ ;   ⇧ '"),
               ("<  >  ?", "⇧ ,   ⇧ .   ⇧ /"), ("`  ~", "key left of 1, with ⇧ for ~")]),
    ("p", "There are no dead keys on the US layout: every key types its character right away."),
])


def pages():
    lay = layout.ACTIVE
    specials = _US if lay.family == "qwerty" else (_MAC_DE if lay.platform == "mac" else _PC_DE)
    left = " ".join(lay.home[f].upper() for f in (layout.LP, layout.LR, layout.LM, layout.LI))
    right = " ".join(lay.home[f].upper() for f in (layout.RI, layout.RM, layout.RR, layout.RP))
    third = {"⌥": " ⌥ works the same way.", "AltGr": " AltGr is always pressed with the right thumb."}
    return [
        ("Home position", [
            ("p", "Sit upright with relaxed shoulders. Forearms roughly level with the keyboard, wrists "
                  "floating instead of pressing on the palm rest."),
            ("p", f"Left fingers rest on {left}, right fingers on {right}. The bumps on F and J let you "
                  "find this position without looking. Thumbs hover over the space bar."),
            ("p", "Every key belongs to exactly one finger — {zones}. A finger reaches from its "
                  "home key and returns right after the stroke."),
            ("kbd", ""),
        ]),
        ("The rules", [
            ("li", "Don't look at your hands. Look at the screen; the on-screen keyboard is your map. Not "
                   "looking is what forces the new motions into memory."),
            ("li", "Accuracy before speed. Aim for 96 % or better. When mistakes pile up, slow down until "
                   "they disappear — speed follows by itself."),
            ("li", "Shift with the opposite hand: letters on the left half get the right Shift, letters on "
                   "the right half the left Shift." + third.get(lay.third, "")),
            ("li", "Keep an even rhythm, like a metronome. Slow down for hard keys instead of rushing the "
                   "easy ones."),
            ("li", "Strike lightly with curved fingers and go back to the home row after every key."),
        ]),
        ("Retraining an old habit", [
            ("p", "You already type, so the old pattern is fast and automatic — and it takes over whenever "
                  "you're in a hurry. That's normal. Plan for it:"),
            ("li", "Expect a dip. For the first weeks you'll be slower than with your old technique. With "
                   "daily practice you usually catch up within a few weeks, and the new technique keeps "
                   "improving where the old one had plateaued."),
            ("li", "Short and often beats long and rare: 2–4 sessions of 5–10 minutes a day (lecture "
                   "breaks, the train), about 15–20 minutes in total."),
            ("li", "Go through the course in order. Move on at ★★; repeat ★ lessons once more if they "
                   "felt shaky."),
            ("li", "Once all letters are learned, use the new technique for low-stakes typing (chats, "
                   "notes). After the capitals stage, switch completely: every quick message typed the "
                   "old way rebuilds the old habit."),
            ("li", "Take the speed test once a week to see the trend. Smart practice takes care of the "
                   "keys that keep tripping you up."),
        ]),
        specials,
        ("How zehn works", [
            ("li", f"Course: {len(course.LESSONS)} short lessons for the {lay.name} layout (Settings → "
                   "Keyboard layout to switch). ★ = passed (accuracy and speed goal), ★★ and ★★★ = "
                   "mastered. 'Continue course' opens the first lesson you haven't passed."),
            ("li", "Block mode (default): a wrong key doesn't advance, so you repeat the correct motion "
                   "instead of fixing text. Free mode behaves like an editor with Backspace."),
            ("li", "Smart practice finds your weakest keys (mistakes and hesitation) and builds a drill "
                   "around them."),
            ("li", "Text practice: built-in texts, the clipboard (copy a paragraph from the slides, then "
                   "pick Clipboard) or any .txt/.md file; zehn remembers where you stopped."),
            ("li", "In lectures: sound is off by default, Esc pauses at once, a lesson takes 1–3 minutes. "
                   "Settings → Lesson length → Short for even quicker rounds."),
            ("li", "From the shell: zehn go · zehn smart · zehn test · zehn clip · zehn file notes.md · "
                   "zehn stats"),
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
        all_pages = pages()
        title, blocks = all_pages[self.page]
        cv.put(0, x, "Technique guide", t.dim)
        dots = " ".join(t.g.page_on if i == self.page else t.g.page_off for i in range(len(all_pages)))
        cv.put(0, x + width - len(dots), dots, t.accent)
        cv.put(2, x, title, t.accent_b)
        y = 4
        for kind, content in blocks:
            if y >= cv.h - 2:
                break
            if isinstance(content, str):
                content = content.replace("★", t.g.star_on).replace(
                    "{zones}", "the numbers below" if t.ascii else "the colours below")
            if kind == "p":
                for line in wrap(content, width):
                    cv.put(y, x, line, t.text)
                    y += 1
                y += 1
            elif kind == "li":
                lines = wrap(content, width - 3)
                cv.put(y, x, t.g.bullet, t.accent_b)
                for line in lines:
                    cv.put(y, x + 3, line, t.text)
                    y += 1
                y += 1
            elif kind == "table":
                col = max(len(sym) for sym, _ in content) + 3
                for sym, keys in content:
                    cv.put(y, x + 3, sym, t.bold)
                    cv.put(y, x + 3 + col, keys, t.accent)
                    y += 1
                y += 1
            elif kind == "kbd":
                size = kb.fit(cv.w - 2, cv.h - y - 4, ascii=t.ascii)
                if size:
                    unit, tall = size
                    kw, kh = kb.dims(unit, tall, t.ascii)
                    if t.ascii:  # no colours: show each key's finger number instead
                        kb.draw(cv, y, (cv.w - kw) // 2, unit, tall, labels=kb.finger_numbers(),
                                targets=set(layout.HOME.values()))
                    else:
                        kb.draw(cv, y, (cv.w - kw) // 2, unit, tall, targets=set(layout.HOME.values()))
                    y += kh + 1
                    cv.center_segments(y, kb.legend(t))
                    y += 2
        cv.put(cv.h - 1, x, f"{self.page + 1}/{len(all_pages)} · ← → page · Esc back", t.faint)

    def on_key(self, key: str) -> None:
        if key in ("<right>", " ", "<enter>", "l", "<tab>"):
            if self.page < len(pages()) - 1:
                self.page += 1
            elif key in ("<enter>", " "):
                self.app.pop()
        elif key in ("<left>", "h", "<btab>"):
            self.page = max(0, self.page - 1)
        elif key in ("<esc>", "q"):
            self.app.pop()
