"""Word lists and practice texts shipped in zehn/data."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Tuple

DATA_DIR = Path(__file__).resolve().parent / "data"

# id -> (title, file, description)
SOURCES = {
    "pangrams": ("Pangrams", "pangrams.txt", "every letter in one sentence, German and English"),
    "de": ("Deutsche Sätze", "sentences_de.txt", "everyday German"),
    "fach": ("Fachtexte", "fach_de.txt", "Mechanik, Thermo, E-Technik, Chemie, Mathe, Informatik"),
    "en": ("English", "sentences_en.txt", "everyday English"),
    "code": ("Code & LaTeX", "code.txt", "Python, LaTeX, shell: symbols and ⌥ keys"),
}


@lru_cache(maxsize=None)
def words(lang: str) -> Tuple[str, ...]:
    """Words of a language, roughly most common first, without duplicates."""
    text = (DATA_DIR / f"words_{lang}.txt").read_text(encoding="utf-8")
    return tuple(dict.fromkeys(text.split()))


@lru_cache(maxsize=None)
def lines(source: str) -> Tuple[str, ...]:
    text = (DATA_DIR / SOURCES[source][1]).read_text(encoding="utf-8")
    return tuple(line.strip() for line in text.splitlines() if line.strip())
