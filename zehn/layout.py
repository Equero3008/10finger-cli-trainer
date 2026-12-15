"""Keyboard layouts: key geometry, finger map, and which keystrokes make which character.

Several layouts are defined (see LAYOUTS). One of them is *active*; its tables
are exposed as module attributes (KEY_LIST, KEYS, CHARMAP, TYPEABLE, HOME, ...)
so the rest of the code can simply say `layout.stroke(ch)`. Switch with use().

Geometry is measured in key units (1u = one letter key). Rows: 0 number row,
1 top row, 2 home row, 3 bottom row, 4 space row. Every row is 15u wide.
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from typing import Dict, FrozenSet, List, Optional, Sequence, Tuple

# Fingers ---------------------------------------------------------------
LP, LR, LM, LI = "LP", "LR", "LM", "LI"
RI, RM, RR, RP = "RI", "RM", "RR", "RP"
TH = "TH"  # thumbs (space, option, AltGr)
NO = "NO"  # keys that touch typing doesn't use

FINGER_NAME = {
    LP: "left pinky", LR: "left ring finger", LM: "left middle finger",
    LI: "left index finger", RI: "right index finger", RM: "right middle finger",
    RR: "right ring finger", RP: "right pinky", TH: "thumb", NO: "",
}
LEFT = frozenset({LP, LR, LM, LI})
RIGHT = frozenset({RI, RM, RR, RP})


@dataclass(eq=False)
class Key:
    id: str
    label: str
    finger: str
    row: int
    x: float
    w: float = 1.0
    base: str = ""
    shift: str = ""
    opt: str = ""        # third level: ⌥ on a Mac, AltGr on a PC
    opt_shift: str = ""

    @property
    def cx(self) -> float:
        return self.x + self.w / 2

    @property
    def is_char(self) -> bool:
        return bool(self.base)


@dataclass(frozen=True, eq=False)
class Stroke:
    """How to type one character: key plus modifiers."""

    char: str
    key: Key
    shift: bool = False
    opt: bool = False
    dead: bool = False
    mods: Tuple[Key, ...] = ()

    @property
    def finger(self) -> str:
        return self.key.finger

    def modifiers(self) -> List[Key]:
        """Modifier keys to hold (Shift and ⌥ on the opposite hand, AltGr on the right)."""
        return list(self.mods)


# Row data: (base, shift, third level, third level + shift, finger[, width]) --
_N = ""
_ROW2_LETTERS = [("a", "A", _N, _N, LP), ("s", "S", _N, _N, LR), ("d", "D", _N, _N, LM),
                 ("f", "F", _N, _N, LI), ("g", "G", _N, _N, LI), ("h", "H", _N, _N, RI),
                 ("j", "J", _N, _N, RI), ("k", "K", _N, _N, RM)]

DE_MAC_ROWS = [
    [("^", "°", _N, _N, LP), ("1", "!", _N, _N, LP), ("2", '"', _N, _N, LR), ("3", "§", _N, _N, LM),
     ("4", "$", _N, _N, LI), ("5", "%", "[", _N, LI), ("6", "&", "]", _N, RI), ("7", "/", "|", "\\", RI),
     ("8", "(", "{", _N, RM), ("9", ")", "}", _N, RR), ("0", "=", _N, _N, RP), ("ß", "?", _N, _N, RP),
     ("´", "`", _N, _N, RP)],
    [("q", "Q", _N, _N, LP), ("w", "W", _N, _N, LR), ("e", "E", "€", _N, LM), ("r", "R", _N, _N, LI),
     ("t", "T", _N, _N, LI), ("z", "Z", _N, _N, RI), ("u", "U", _N, _N, RI), ("i", "I", _N, _N, RM),
     ("o", "O", _N, _N, RR), ("p", "P", _N, _N, RP), ("ü", "Ü", _N, _N, RP), ("+", "*", _N, _N, RP)],
    _ROW2_LETTERS + [("l", "L", "@", _N, RR), ("ö", "Ö", _N, _N, RP), ("ä", "Ä", _N, _N, RP),
                     ("#", "'", _N, _N, RP)],
    [("<", ">", _N, _N, LP), ("y", "Y", _N, _N, LP), ("x", "X", _N, _N, LR), ("c", "C", _N, _N, LM),
     ("v", "V", _N, _N, LI), ("b", "B", _N, _N, LI), ("n", "N", "~", _N, RI), ("m", "M", _N, _N, RI),
     (",", ";", _N, _N, RM), (".", ":", _N, _N, RR), ("-", "_", _N, _N, RP)],
]

DE_PC_ROWS = [
    [("^", "°", _N, _N, LP), ("1", "!", _N, _N, LP), ("2", '"', "²", _N, LR), ("3", "§", "³", _N, LM),
     ("4", "$", _N, _N, LI), ("5", "%", _N, _N, LI), ("6", "&", _N, _N, RI), ("7", "/", "{", _N, RI),
     ("8", "(", "[", _N, RM), ("9", ")", "]", _N, RR), ("0", "=", "}", _N, RP), ("ß", "?", "\\", _N, RP),
     ("´", "`", _N, _N, RP)],
    [("q", "Q", "@", _N, LP), ("w", "W", _N, _N, LR), ("e", "E", "€", _N, LM), ("r", "R", _N, _N, LI),
     ("t", "T", _N, _N, LI), ("z", "Z", _N, _N, RI), ("u", "U", _N, _N, RI), ("i", "I", _N, _N, RM),
     ("o", "O", _N, _N, RR), ("p", "P", _N, _N, RP), ("ü", "Ü", _N, _N, RP), ("+", "*", "~", _N, RP)],
    _ROW2_LETTERS + [("l", "L", _N, _N, RR), ("ö", "Ö", _N, _N, RP), ("ä", "Ä", _N, _N, RP),
                     ("#", "'", _N, _N, RP)],
    [("<", ">", "|", _N, LP), ("y", "Y", _N, _N, LP), ("x", "X", _N, _N, LR), ("c", "C", _N, _N, LM),
     ("v", "V", _N, _N, LI), ("b", "B", _N, _N, LI), ("n", "N", _N, _N, RI), ("m", "M", "µ", _N, RI),
     (",", ";", _N, _N, RM), (".", ":", _N, _N, RR), ("-", "_", _N, _N, RP)],
]

US_ROWS = [
    [("`", "~", _N, _N, LP), ("1", "!", _N, _N, LP), ("2", "@", _N, _N, LR), ("3", "#", _N, _N, LM),
     ("4", "$", _N, _N, LI), ("5", "%", _N, _N, LI), ("6", "^", _N, _N, RI), ("7", "&", _N, _N, RI),
     ("8", "*", _N, _N, RM), ("9", "(", _N, _N, RR), ("0", ")", _N, _N, RP), ("-", "_", _N, _N, RP),
     ("=", "+", _N, _N, RP)],
    [("q", "Q", _N, _N, LP), ("w", "W", _N, _N, LR), ("e", "E", _N, _N, LM), ("r", "R", _N, _N, LI),
     ("t", "T", _N, _N, LI), ("y", "Y", _N, _N, RI), ("u", "U", _N, _N, RI), ("i", "I", _N, _N, RM),
     ("o", "O", _N, _N, RR), ("p", "P", _N, _N, RP), ("[", "{", _N, _N, RP), ("]", "}", _N, _N, RP),
     ("\\", "|", _N, _N, RP, 1.5)],
    _ROW2_LETTERS + [("l", "L", _N, _N, RR), (";", ":", _N, _N, RP), ("'", '"', _N, _N, RP)],
    [("z", "Z", _N, _N, LP), ("x", "X", _N, _N, LR), ("c", "C", _N, _N, LM), ("v", "V", _N, _N, LI),
     ("b", "B", _N, _N, LI), ("n", "N", _N, _N, RI), ("m", "M", _N, _N, RI), (",", "<", _N, _N, RM),
     (".", ">", _N, _N, RR), ("/", "?", _N, _N, RP)],
]

# Special keys: (id, label, finger, row, x, width) ------------------------
ISO_SPECIAL = [
    ("backspace", "⌫", RP, 0, 13.0, 2.0), ("tab", "⇥", LP, 1, 0.0, 1.5), ("enter", "⏎", RP, 1, 13.5, 1.5),
    ("caps", "⇪", LP, 2, 0.0, 1.75), ("enter2", "", RP, 2, 13.75, 1.25),
    ("shift_l", "⇧", LP, 3, 0.0, 1.25), ("shift_r", "⇧", RP, 3, 12.25, 2.75),
]
ANSI_SPECIAL = [
    ("backspace", "⌫", RP, 0, 13.0, 2.0), ("tab", "⇥", LP, 1, 0.0, 1.5),
    ("caps", "⇪", LP, 2, 0.0, 1.75), ("enter", "⏎", RP, 2, 12.75, 2.25),
    ("shift_l", "⇧", LP, 3, 0.0, 2.25), ("shift_r", "⇧", RP, 3, 12.25, 2.75),
]
MAC_BOTTOM = [
    ("fn", "fn", NO, 4, 0.0, 1.0), ("ctrl", "⌃", NO, 4, 1.0, 1.0), ("opt_l", "⌥", TH, 4, 2.0, 1.0),
    ("cmd_l", "⌘", NO, 4, 3.0, 1.25), ("space", "", TH, 4, 4.25, 5.5), ("cmd_r", "⌘", NO, 4, 9.75, 1.25),
    ("opt_r", "⌥", TH, 4, 11.0, 1.0), ("left", "◂", NO, 4, 12.0, 1.0), ("updown", "▴▾", NO, 4, 13.0, 1.0),
    ("right", "▸", NO, 4, 14.0, 1.0),
]


def _pc_bottom(right_alt: Tuple[str, str, str]) -> list:
    rid, rlabel, rfinger = right_alt
    return [("ctrl_l", "ctrl", NO, 4, 0.0, 1.25), ("win_l", "win", NO, 4, 1.25, 1.25),
            ("alt_l", "alt", NO, 4, 2.5, 1.25), ("space", "", TH, 4, 3.75, 6.25),
            (rid, rlabel, rfinger, 4, 10.0, 1.25), ("win_r", "win", NO, 4, 11.25, 1.25),
            ("menu", "≣", NO, 4, 12.5, 1.25), ("ctrl_r", "ctrl", NO, 4, 13.75, 1.25)]


class Layout:
    def __init__(self, id: str, name: str, short: str, family: str, platform: str, iso: bool,
                 rows: Sequence[Sequence[tuple]], bottom: list, home_rp: str, dead: str,
                 third: str = ""):
        self.id, self.name, self.short = id, name, short
        self.family = family        # qwertz | qwerty: layouts of a family share a course
        self.platform = platform    # mac | pc
        self.iso = iso
        self.third = third          # how the third level is called: "⌥", "AltGr" or ""
        self.home = {LP: "a", LR: "s", LM: "d", LI: "f", RI: "j", RM: "k", RR: "l", RP: home_rp}
        self.dead: FrozenSet[str] = frozenset(dead)
        starts = (0.0, 1.5, 1.75, 1.25 if iso else 2.25)
        keys: List[Key] = []
        for row, items in enumerate(rows):
            x = starts[row]
            for item in items:
                base, shift, opt, opt_shift, finger = item[:5]
                w = item[5] if len(item) > 5 else 1.0
                keys.append(Key(base, base, finger, row, x, w, base, shift, opt, opt_shift))
                x += w
        for kid, label, finger, row, x, w in (ISO_SPECIAL if iso else ANSI_SPECIAL) + bottom:
            keys.append(Key(kid, label, finger, row, x, w))
        self.keys = keys
        self.by_id: Dict[str, Key] = {k.id: k for k in keys}

        third_l = "opt_l" if platform == "mac" else "altgr"
        third_r = "opt_r" if platform == "mac" else "altgr"
        self.charmap: Dict[str, Stroke] = {" ": Stroke(" ", self.by_id["space"])}
        for k in keys:
            left = k.finger in LEFT
            for ch, sh, op in ((k.base, False, False), (k.shift, True, False),
                               (k.opt, False, True), (k.opt_shift, True, True)):
                if not ch or ch in self.charmap:
                    continue
                mods = []
                if sh:
                    mods.append(self.by_id["shift_r" if left else "shift_l"])
                if op:
                    mods.append(self.by_id[third_r if left else third_l])
                self.charmap[ch] = Stroke(ch, k, sh, op, ch in self.dead, tuple(mods))
        self.typeable: FrozenSet[str] = frozenset(self.charmap)
        # Mac terminals with "Option as Meta" send ESC + key instead of the ⌥ character
        self.meta_map: Dict[str, str] = {}
        if platform == "mac":
            for k in keys:
                if k.opt:
                    self.meta_map[k.base] = k.opt
                if k.opt_shift:
                    self.meta_map[k.shift] = k.opt_shift

    def home_text(self) -> str:
        """'A S D F · J K L Ö'"""
        h = self.home
        return " ".join(h[f].upper() for f in (LP, LR, LM, LI)) + " · " + \
            " ".join(h[f].upper() for f in (RI, RM, RR, RP))


LAYOUTS: Dict[str, Layout] = {
    "de-mac": Layout("de-mac", "Apple German ISO", "Deutsch · Mac", "qwertz", "mac", True,
                     DE_MAC_ROWS, MAC_BOTTOM, "ö", "^´`~", "⌥"),
    "de-pc": Layout("de-pc", "German QWERTZ (PC)", "Deutsch · PC", "qwertz", "pc", True,
                    DE_PC_ROWS, _pc_bottom(("altgr", "AltGr", TH)), "ö", "^´`", "AltGr"),
    "us-mac": Layout("us-mac", "US QWERTY (Mac)", "US · Mac", "qwerty", "mac", False,
                     US_ROWS, MAC_BOTTOM, ";", ""),
    "us-pc": Layout("us-pc", "US QWERTY (PC)", "US · PC", "qwerty", "pc", False,
                    US_ROWS, _pc_bottom(("alt_r", "alt", NO)), ";", ""),
}
DEFAULT = "de-mac"

# The active layout ------------------------------------------------------
ACTIVE: Layout
NAME = ""
KEY_LIST: List[Key] = []
KEYS: Dict[str, Key] = {}
CHARMAP: Dict[str, Stroke] = {}
TYPEABLE: FrozenSet[str] = frozenset()
META_MAP: Dict[str, str] = {}
HOME: Dict[str, str] = {}
DEAD: FrozenSet[str] = frozenset()


def use(layout_id: str) -> Layout:
    """Make a layout the active one (unknown ids fall back to the default)."""
    global ACTIVE, NAME, KEY_LIST, KEYS, CHARMAP, TYPEABLE, META_MAP, HOME, DEAD
    lay = LAYOUTS.get(layout_id) or LAYOUTS[DEFAULT]
    ACTIVE, NAME = lay, lay.name
    KEY_LIST, KEYS, CHARMAP, TYPEABLE = lay.keys, lay.by_id, lay.charmap, lay.typeable
    META_MAP, HOME, DEAD = lay.meta_map, lay.home, lay.dead
    return lay


use(DEFAULT)


def stroke(ch: str) -> Optional[Stroke]:
    return CHARMAP.get(ch)


def reach(st: Stroke) -> str:
    """Where the key is, seen from its finger's home key: 'up-left from J'."""
    key = st.key
    if key.id == "space":
        return "space bar"
    home_ch = HOME.get(key.finger)
    if not home_ch:
        return ""
    home = KEYS[home_ch]
    if key is home:
        return "home key"
    dy = key.row - home.row
    dx = key.cx - home.cx
    vert = {-2: "two rows up", -1: "up", 1: "down"}.get(dy, "")
    horiz = ""
    if abs(dx) >= 0.45:
        horiz = "left" if dx < 0 else "right"
        if abs(dx) > 1.5:
            horiz = "far " + horiz
    if vert and horiz:
        way = f"{vert}-{horiz}" if " " not in vert + horiz else f"{vert}, {horiz}"
    else:
        way = vert or horiz
    return f"{way} from {home_ch.upper()}"


def modifier_text(mod: Key) -> Tuple[str, str]:
    """('⇧ right', 'right pinky') for a modifier key."""
    if mod.id == "altgr":
        return "AltGr", "right thumb"
    side = "left" if mod.id.endswith("_l") else "right"
    if mod.id.startswith("shift"):
        return f"⇧ {side}", f"{side} pinky"
    return f"⌥ {side}", f"{side} thumb"


# Text import ------------------------------------------------------------
_REPLACE = {
    "“": '"', "”": '"', "„": '"', "‟": '"', "«": '"', "»": '"',
    "‘": "'", "’": "'", "‚": "'", "‹": "'", "›": "'",
    "–": "-", "—": "-", "‐": "-", "‑": "-", "−": "-",
    "…": "...", "•": "-", "·": ".", "×": "x", "ẞ": "SS", "´": "'",
}
# used only when the active layout has no key for the character
_SPELL_OUT = {"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss",
              "€": "EUR", "§": "S", "°": " deg"}


def normalize_text(text: str) -> Tuple[str, int]:
    """Make arbitrary text typeable on the active layout.

    Typographic quotes and dashes become keyboard ones, accents without a key
    are stripped (é -> e), umlauts are spelled out on layouts without them,
    and accent dead keys become apostrophes. Returns (text, dropped count).
    """
    out: List[str] = []
    dropped = 0
    for ch in unicodedata.normalize("NFC", text):
        if ch.isspace():
            out.append(" ")
            continue
        for c in _REPLACE.get(ch, ch):
            if c in "´`" and c in DEAD:
                c = "'"
            if c in TYPEABLE:
                out.append(c)
                continue
            if c in _SPELL_OUT and all(x in TYPEABLE for x in _SPELL_OUT[c]):
                out.append(_SPELL_OUT[c])
                continue
            base = "".join(b for b in unicodedata.normalize("NFKD", c) if not unicodedata.combining(b))
            if base and all(b in TYPEABLE and not (b in "´`" and b in DEAD) for b in base):
                out.append(base)
            else:
                dropped += 1
    return " ".join("".join(out).split()), dropped
