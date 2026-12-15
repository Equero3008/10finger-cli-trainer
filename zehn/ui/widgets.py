"""Small visual building blocks: logo, big digits, bars, sparklines.

Every widget has a classic (block graphics) and an ASCII form; the ASCII form
is chosen through the theme (`theme.ascii` / `theme.g`).
"""
from __future__ import annotations

from typing import List, Sequence

LOGO = [
    "▀▀█ █▀▀ █ █ █▀▄",
    "▄▀  █▀▀ █▀█ █ █",
    "▀▀▀ ▀▀▀ ▀ ▀ ▀ ▀",
]

_FIGLET = {  # "standard" figlet letters
    "z": ["     ", " ____", "|_  /", " / / ", "/___|"],
    "e": ["      ", "  ___ ", " / _ \\", "|  __/", " \\___|"],
    "h": [" _     ", "| |__  ", "| '_ \\ ", "| | | |", "|_| |_|"],
    "n": ["       ", " _ __  ", "| '_ \\ ", "| | | |", "|_| |_|"],
}
ASCII_LOGO = ["".join(_FIGLET[ch][row] for ch in "zehn") for row in range(5)]

_BIG = {
    "0": ("█▀█", "█ █", "▀▀▀"), "1": ("▀█ ", " █ ", "▀▀▀"), "2": ("▀▀█", "█▀▀", "▀▀▀"),
    "3": ("▀▀█", " ▀█", "▀▀▀"), "4": ("█ █", "▀▀█", "  ▀"), "5": ("█▀▀", "▀▀█", "▀▀▀"),
    "6": ("█▀▀", "█▀█", "▀▀▀"), "7": ("▀▀█", "  █", "  ▀"), "8": ("█▀█", "█▀█", "▀▀▀"),
    "9": ("█▀█", "▀▀█", "▀▀▀"), ".": (" ", " ", "▀"), " ": ("  ", "  ", "  "),
}
_SEGMENTS = {  # seven-segment ASCII digits
    "0": (" _ ", "| |", "|_|"), "1": ("   ", "  |", "  |"), "2": (" _ ", " _|", "|_ "),
    "3": (" _ ", " _|", " _|"), "4": ("   ", "|_|", "  |"), "5": (" _ ", "|_ ", " _|"),
    "6": (" _ ", "|_ ", "|_|"), "7": (" _ ", "  |", "  |"), "8": (" _ ", "|_|", "|_|"),
    "9": (" _ ", "|_|", " _|"), ".": (" ", " ", "."), " ": ("  ", "  ", "  "),
}

SPARK = "▁▂▃▄▅▆▇█"
ASCII_SPARK = "_.:-=+*#"


def logo(ascii: bool = False) -> List[str]:
    return ASCII_LOGO if ascii else LOGO


def big(text: str, ascii: bool = False) -> List[str]:
    font = _SEGMENTS if ascii else _BIG
    rows = ["", "", ""]
    for i, ch in enumerate(text):
        glyph = font.get(ch, font[" "])
        for r in range(3):
            rows[r] += ("" if i == 0 else " ") + glyph[r]
    return rows


def progress(cv, y: int, x: int, w: int, frac: float, on: int, off: int) -> None:
    g = cv.t.g
    if g.ascii:  # [=====-----]
        inner = max(0, w - 2)
        n = max(0, min(inner, round(frac * inner)))
        cv.put(y, x, "[", off)
        cv.put(y, x + 1, g.bar_on * n, on)
        cv.put(y, x + 1 + n, g.bar_off * (inner - n), off)
        cv.put(y, x + 1 + inner, "]", off)
        return
    n = max(0, min(w, round(frac * w)))
    cv.put(y, x, g.bar_on * n, on)
    cv.put(y, x + n, g.bar_off * (w - n), off)


def sparkline(values: Sequence[float], ascii: bool = False) -> str:
    ramp = ASCII_SPARK if ascii else SPARK
    if not values:
        return ""
    lo, hi = min(values), max(values)
    if hi - lo < 1e-9:
        return ramp[3] * len(values)
    return "".join(ramp[min(7, int((v - lo) / (hi - lo) * 7 + 0.5))] for v in values)


def vbars(values: Sequence[float], height: int, ascii: bool = False) -> List[str]:
    """Vertical bar chart, one column per value, rows top to bottom."""
    hi = max(values) if values else 0
    rows = []
    for r in range(height):
        row = ""
        for v in values:
            eighths = v / hi * height * 8 if hi else 0
            fill = eighths - (height - 1 - r) * 8
            if ascii:
                row += "#" if fill >= 6 else ":" if fill >= 3 else "." if (fill >= 1 or (r == height - 1 and v > 0)) else " "
            elif fill >= 8:
                row += "█"
            elif fill >= 1:
                row += SPARK[int(fill) - 1]
            elif r == height - 1 and v > 0:
                row += "▁"
            else:
                row += " "
        rows.append(row)
    return rows


def fmt_secs(secs: float) -> str:
    secs = int(round(secs))
    if secs >= 3600:
        return f"{secs // 3600}:{secs // 60 % 60:02d}:{secs % 60:02d}"
    return f"{secs // 60}:{secs % 60:02d}"


def star_segments(theme, n: int, sep: str = "") -> list:
    on, off = theme.g.star_on, theme.g.star_off
    return [(sep.join(on * n), theme.star), (sep if n and n < 3 else "", 0),
            (sep.join(off * (3 - n)), theme.star_off)]


def stars_text(theme, n: int) -> str:
    return theme.g.star_on * n + theme.g.star_off * (3 - n)
