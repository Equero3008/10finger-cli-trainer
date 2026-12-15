"""Small visual building blocks: logo, big digits, bars, sparklines."""
from __future__ import annotations

from typing import List, Sequence

LOGO = [
    "▀▀█ █▀▀ █ █ █▀▄",
    "▄▀  █▀▀ █▀█ █ █",
    "▀▀▀ ▀▀▀ ▀ ▀ ▀ ▀",
]

_BIG = {
    "0": ("█▀█", "█ █", "▀▀▀"), "1": ("▀█ ", " █ ", "▀▀▀"), "2": ("▀▀█", "█▀▀", "▀▀▀"),
    "3": ("▀▀█", " ▀█", "▀▀▀"), "4": ("█ █", "▀▀█", "  ▀"), "5": ("█▀▀", "▀▀█", "▀▀▀"),
    "6": ("█▀▀", "█▀█", "▀▀▀"), "7": ("▀▀█", "  █", "  ▀"), "8": ("█▀█", "█▀█", "▀▀▀"),
    "9": ("█▀█", "▀▀█", "▀▀▀"), ".": (" ", " ", "▀"), " ": ("  ", "  ", "  "),
}

SPARK = "▁▂▃▄▅▆▇█"


def big(text: str) -> List[str]:
    rows = ["", "", ""]
    for i, ch in enumerate(text):
        glyph = _BIG.get(ch, _BIG[" "])
        for r in range(3):
            rows[r] += ("" if i == 0 else " ") + glyph[r]
    return rows


def progress(cv, y: int, x: int, w: int, frac: float, on: int, off: int) -> None:
    n = max(0, min(w, round(frac * w)))
    cv.put(y, x, "━" * n, on)
    cv.put(y, x + n, "─" * (w - n), off)


def sparkline(values: Sequence[float]) -> str:
    if not values:
        return ""
    lo, hi = min(values), max(values)
    if hi - lo < 1e-9:
        return SPARK[3] * len(values)
    return "".join(SPARK[min(7, int((v - lo) / (hi - lo) * 7 + 0.5))] for v in values)


def vbars(values: Sequence[float], height: int) -> List[str]:
    """Vertical bar chart, one column per value, rows top to bottom."""
    hi = max(values) if values else 0
    rows = []
    for r in range(height):
        row = ""
        for v in values:
            eighths = v / hi * height * 8 if hi else 0
            fill = eighths - (height - 1 - r) * 8
            if fill >= 8:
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
    return [(sep.join("★" * n), theme.star), (sep if n and n < 3 else "", 0),
            (sep.join("☆" * (3 - n)), theme.star_off)]
