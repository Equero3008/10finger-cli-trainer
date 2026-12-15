"""Draw the active keyboard layout with finger colours."""
from __future__ import annotations

from typing import Dict, Iterable, Optional, Set, Tuple

from .. import layout

# (unit width in columns, tall keys with two legend lines)
SIZES = ((6, True), (5, True), (6, False), (5, False), (4, False))
_UNUSED = frozenset({"tab", "caps", "enter", "enter2", "backspace"})


def dims(unit: int, tall: bool) -> Tuple[int, int]:
    return 15 * unit - 1, (14 if tall else 5)


def fit(width: int, height: int, allow_tall: bool = True) -> Optional[Tuple[int, int]]:
    for unit, tall in SIZES:
        if tall and not allow_tall:
            continue
        w, h = dims(unit, tall)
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


_SHORT = {"AltGr": "AGr", "ctrl": "ctl"}


def _center(s: str, w: int) -> str:
    if len(s) > w:
        s = _SHORT.get(s, s[:w])
    left = max(0, (w - len(s)) // 2)
    return (" " * left + s).ljust(w)[:w]


def draw(cv, y: int, x: int, unit: int, tall: bool, *, targets: Iterable[str] = (),
         labels: Optional[Dict[str, str]] = None, wrong: Optional[str] = None,
         enabled: Optional[Set[str]] = None, heat: Optional[Dict[str, int]] = None) -> None:
    t = cv.t
    targets = set(targets)
    labels = labels or {}
    pitch = 3 if tall else 1
    for key in layout.KEY_LIST:
        x0 = x + round(key.x * unit)
        kw = x + round((key.x + key.w) * unit) - 1 - x0
        if kw <= 0:
            continue
        y0 = y + key.row * pitch
        if wrong is not None and key.id == wrong:
            style = alt = t.key_wrong
        elif heat is not None:
            lvl = heat.get(key.id)
            style = alt = t.key_off if lvl is None else t.heat(lvl)
        else:
            if key.id in targets:
                state = "target"
            elif key.finger == layout.NO or key.id in _UNUSED:
                state = "off"
            elif enabled is None or key.id in enabled:
                state = "normal"
            else:
                state = "off"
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


def legend(theme) -> list:
    """Coloured chips naming the finger colours."""
    segs = []
    for finger, name in ((layout.LP, "pinky"), (layout.LR, "ring"), (layout.LM, "middle"),
                         (layout.LI, "left index"), (layout.RI, "right index"), (layout.TH, "thumbs")):
        segs.append(("   ", theme.key(finger, "normal")))
        segs.append((f" {name}   ", theme.dim))
    return segs
