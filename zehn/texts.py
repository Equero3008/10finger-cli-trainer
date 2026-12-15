"""Your own texts: files and the clipboard, cut into practice-sized chunks."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Tuple

from . import layout

BINARY_SUFFIXES = {".pdf", ".doc", ".docx", ".pages", ".key", ".ppt", ".pptx", ".xls",
                   ".xlsx", ".numbers", ".zip", ".png", ".jpg", ".jpeg", ".heic", ".epub", ".rtf"}
MAX_BYTES = 5_000_000


class TextError(Exception):
    pass


def clean_path(raw: str) -> Path:
    """Accept paths dragged from Finder ('/a/b\\ c.md') or pasted in quotes."""
    s = raw.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "'\"":
        s = s[1:-1]
    s = re.sub(r"\\(.)", r"\1", s)
    return Path(s).expanduser()


def load_file(path) -> Tuple[str, str]:
    """(typeable text, resolved path used as bookmark key)."""
    p = Path(path).expanduser()
    if not p.is_file():
        raise TextError(f"File not found: {p}")
    if p.suffix.lower() in BINARY_SUFFIXES:
        raise TextError(f"{p.suffix} isn't plain text. Open it, copy the text and use Clipboard instead.")
    if p.stat().st_size > MAX_BYTES:
        raise TextError("That file is larger than 5 MB.")
    raw = p.read_bytes()
    if b"\x00" in raw[:4096]:
        raise TextError("That looks like a binary file, not text.")
    text, _ = layout.normalize_text(raw.decode("utf-8", errors="replace"))
    if len(text) < 10:
        raise TextError("No typeable text in that file.")
    return text, str(p.resolve())


def clipboard() -> str:
    try:
        out = subprocess.run(["pbpaste"], capture_output=True, text=True, timeout=3).stdout
    except (OSError, subprocess.SubprocessError) as exc:
        raise TextError(f"Could not read the clipboard ({exc}).")
    text, _ = layout.normalize_text(out)
    if len(text) < 10:
        raise TextError("The clipboard has no text to type. Copy some text first (⌘C).")
    return text


def chunk(text: str, offset: int, size: int) -> Tuple[str, int]:
    """Cut a piece of about `size` characters at `offset`, ending at a sentence
    end where possible. Returns (piece, offset of the next piece)."""
    n = len(text)
    if offset < 0 or offset >= n:
        offset = 0
    end = offset + size
    if end >= n - 40:
        end = n
    else:
        m = re.search(r"[.!?] ", text[end:end + size // 2])
        if m:
            end = end + m.start() + 1
        else:
            sp = text.find(" ", end)
            end = sp if sp != -1 else n
    piece = text[offset:end].strip()
    while end < n and text[end] == " ":
        end += 1
    return piece, end
