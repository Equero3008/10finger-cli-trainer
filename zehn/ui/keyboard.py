"""Draw the active keyboard layout.

Classic design: coloured key caps, one colour per finger.
ASCII design: key borders drawn with + - | (or [q] brackets when space is
short), the key to press in reverse video, no finger colours.
"""
from __future__ import annotations

import math
from typing import Dict, Iterable, List, Optional, Set, Tuple

from .. import layout

# (unit width in columns, tall): tall = two legend lines (classic) or boxed keys (ascii)
SIZES = ((6, True), (5, True), (6, False), (5, False), (4, False))
ASCII_SIZES = ((6, True), (4, True), (5, False), (4, False))  # odd inner widths centre the letters
_UNUSED = frozenset({"tab", "caps", "enter", "enter2", "backspace"})

# names for special keys in the ASCII design, longest first
ASCII_NAMES = {
    "⌫": ("backspace", "bksp", "<-"), "⇥": ("tab", "->"), "⏎": ("enter", "ret"),
    "⇪": ("caps", "cap"), "⇧": ("shift", "shft", "sh"), "⌥": ("opt", "op"), "⌘": ("cmd", "cm"),
    "⌃": ("ctrl", "ctl"), "fn": ("fn",), "◂": ("<",), "▴▾": ("^v", "^"), "▸": (">",),
    "≣": ("menu", "mnu"), "AltGr": ("AltGr", "AGr", "Gr"), "win": ("win",), "alt": ("alt",),
    "ctrl": ("ctrl", "ctl"),
}
HEAT_MARKS = " .:*#"   # heat level 0..4 in the ASCII design


def dims(unit: int, tall: bool, ascii: bool = False) -> Tuple[int, int]:
    if ascii:
        return (15 * unit + 1, 11) if tall else (15 * unit, 5)
    return 15 * unit - 1, (14 if tall else 5)


def fit(width: int, height: int, allow_tall: bool = True, ascii: bool = False) -> Optional[Tuple[int, int]]:
    for unit, tall in (ASCII_SIZES if ascii else SIZES):
        if tall and not allow_tall:
            continue
        w, h = dims(unit, tall, ascii)
        if w <= width and h <= height:
            return unit, tall
    return None


def enabled_keys(chars: Iterable[str]) -> Set[str]:
    ids = {"space"}
    for ch in chars:
        st = layout.stroke(ch)
        if st:
            ids.add(st.key.id)
            ids.update(m.id for m in st.modifiers())
    return ids


def target_for(ch: Optional[str]) -> Tuple[Set[str], Dict[str, str]]:
    """Keys to highlight for typing ch, and the legend to show on them."""
    st = layout.stroke(ch) if ch else None
    if st is None:
        return set(), {}
    ids = {st.key.id} | {m.id for m in st.modifiers()}
    labels = {st.key.id: ch} if ch != " " and ch != st.key.label else {}
    return ids, labels


def finger_numbers() -> Dict[str, str]:
    """Key id -> finger number (1-4 left pinky..index, 5-8 right index..pinky)."""
    num = {layout.LP: "1", layout.LR: "2", layout.LM: "3", layout.LI: "4",
           layout.RI: "5", layout.RM: "6", layout.RR: "7", layout.RP: "8"}
    return {k.id: num[k.finger] for k in layout.KEY_LIST if k.is_char and k.finger in num}


_SHORT = {"AltGr": "AGr", "ctrl": "ctl"}


def col(units: float, unit: int) -> int:
    """Key units -> columns, rounding halves up (round() would alternate 4/6-wide keys)."""
    return int(math.floor(units * unit + 0.5))


def _center(s: str, w: int) -> str:
    if len(s) > w:
        s = _SHORT.get(s, s[:w])
    left = max(0, (w - len(s)) // 2)
    return (" " * left + s).ljust(w)[:w]


def _state(key, targets, enabled) -> str:
    if key.id in targets:
        return "target"
    if key.finger == layout.NO or key.id in _UNUSED:
        return "off"
    if enabled is None or key.id in enabled:
        return "normal"
    return "off"


def draw(cv, y: int, x: int, unit: int, tall: bool, *, targets: Iterable[str] = (),
         labels: Optional[Dict[str, str]] = None, wrong: Optional[str] = None,
         enabled: Optional[Set[str]] = None, heat: Optional[Dict[str, int]] = None) -> None:
    if cv.t.ascii:
        _draw_ascii(cv, y, x, unit, tall, set(targets), labels or {}, wrong, enabled, heat)
        return
    t = cv.t
    targets = set(targets)
    labels = labels or {}
    pitch = 3 if tall else 1
    for key in layout.KEY_LIST:
        x0 = x + col(key.x, unit)
        kw = x + col(key.x + key.w, unit) - 1 - x0
        if kw <= 0:
            continue
        y0 = y + key.row * pitch
        if wrong is not None and key.id == wrong:
            style = alt = t.key_wrong
        elif heat is not None:
            lvl = heat.get(key.id)
            style = alt = t.key_off if lvl is None else t.heat(lvl)
        else:
            state = _state(key, targets, enabled)
            style, alt = t.key(key.finger, state), t.key(key.finger, state, alt=True)

        override = labels.get(key.id)
        if not tall:
            cv.put(y0, x0, _center(override or key.label, kw), style)
            continue
        # tall: shifted legend on top, base legend below, ⌥ legend top-right
        if key.is_char:
            letter = key.base.isalpha() and key.base != "ß"
            top = _center(key.shift if (key.shift and not letter) else "", kw)
            bottom = _center(override if (override and letter) else key.base, kw)
        else:
            top, bottom = _center(key.label, kw), " " * kw
        cv.put(y0, x0, top, style)
        cv.put(y0 + 1, x0, bottom, style)
        if key.is_char and key.opt and kw >= 3:
            cv.put(y0, x0 + kw - 1, key.opt, alt)
        if key.id == "enter2":  # join the two parts of the ISO Enter key
            cv.put(y0 - 1, x0, " " * kw, style)


# ASCII design ------------------------------------------------------------
def _ascii_label(key, override: Optional[str], width: int) -> str:
    if override:
        text = override
    elif key.is_char:
        text = key.base
    else:
        text = next((n for n in ASCII_NAMES.get(key.label, (key.label,)) if len(n) <= width), "")
    return _center(text, width)


def _ascii_style(t, key, targets, wrong, enabled, heat) -> int:
    if wrong is not None and key.id == wrong:
        return t.key_wrong
    if heat is not None:
        lvl = heat.get(key.id)
        return t.key_off if lvl is None else t.heat(lvl)
    return t.key(key.finger, _state(key, targets, enabled))


def _draw_ascii(cv, y, x, unit, tall, targets, labels, wrong, enabled, heat) -> None:
    t = cv.t
    rows: List[list] = [[k for k in layout.KEY_LIST if k.row == r] for r in range(5)]
    span = lambda k: (col(k.x, unit), col(k.x + k.w, unit))  # noqa: E731

    if not tall:  # one line per row: [ q ][ w ][ e ]
        for r, keys in enumerate(rows):
            for k in keys:
                x0, x1 = span(k)
                inner = x1 - x0 - 2
                if inner < 1:
                    continue
                style = _ascii_style(t, k, targets, wrong, enabled, heat)
                cv.put(y + r, x + x0, "[", t.faint)
                cv.put(y + r, x + x0 + 1, _ascii_label(k, labels.get(k.id), inner), style)
                cv.put(y + r, x + x1 - 1, "]", t.faint)
        return

    # classic ASCII-art keys, two lines per row:   | q | w |
    #                                             |___|___|
    # the underscores of one row are the top edge of the row below
    width = 15 * unit
    merged: Set[int] = set()  # where the two halves of the ISO Enter key meet
    if "enter2" in layout.KEYS:
        (a0, a1), (b0, b1) = span(layout.KEYS["enter"]), span(layout.KEYS["enter2"])
        merged = set(range(max(a0, b0) + 1, min(a1, b1)))
    top = [" "] * (width + 1)
    for k in rows[0]:
        x0, x1 = span(k)
        for c in range(x0 + 1, x1):
            top[c] = "_"
    cv.put(y, x, "".join(top), t.faint)
    for r, keys in enumerate(rows):
        yl, yb = y + 2 * r + 1, y + 2 * r + 2
        for k in keys:
            x0, x1 = span(k)
            inner = x1 - x0 - 1
            cv.put(yl, x + x0, "|", t.faint)
            cv.put(yb, x + x0, "|", t.faint)
            if inner <= 0:
                continue
            style = _ascii_style(t, k, targets, wrong, enabled, heat)
            lit = style in (t.key_wrong, t.key(k.finger, "target"))
            cv.put(yl, x + x0 + 1, _ascii_label(k, labels.get(k.id), inner), style)
            bottom = "".join(" " if (k.id == "enter" and c in merged) else "_" for c in range(x0 + 1, x1))
            cv.put(yb, x + x0 + 1, bottom, style if lit else t.faint)
            if heat is not None and heat.get(k.id) and inner >= 3:
                cv.put(yl, x + x1 - 1, HEAT_MARKS[min(4, heat[k.id])], style)
        cv.put(yl, x + width, "|", t.faint)
        cv.put(yb, x + width, "|", t.faint)


def legend(theme) -> list:
    """Chips naming the finger colours (classic) or the finger numbers (ASCII)."""
    if theme.ascii:
        return [("1 2 3 4", theme.bold), (" left pinky → index      ", theme.dim),
                ("5 6 7 8", theme.bold), (" right index → pinky", theme.dim)]
    segs = []
    for finger, name in ((layout.LP, "pinky"), (layout.LR, "ring"), (layout.LM, "middle"),
                         (layout.LI, "left index"), (layout.RI, "right index"), (layout.TH, "thumbs")):
        segs.append(("   ", theme.key(finger, "normal")))
        segs.append((f" {name}   ", theme.dim))
    return segs
