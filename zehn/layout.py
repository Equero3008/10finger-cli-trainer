"""Apple German ISO keyboard (macOS input source "German" / "Deutsch").

Everything zehn knows about the physical keyboard lives here: key geometry
(for drawing), which finger owns which key, and which keystroke produces
which character.

Geometry is measured in key units (1u = one letter key).  Rows: 0 number
row, 1 top row, 2 home row, 3 bottom row, 4 space row.
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

# Fingers ---------------------------------------------------------------
LP, LR, LM, LI = "LP", "LR", "LM", "LI"
RI, RM, RR, RP = "RI", "RM", "RR", "RP"
TH = "TH"  # thumbs (space, option)
NO = "NO"  # keys that touch typing doesn't use

FINGER_NAME = {
    LP: "left pinky", LR: "left ring finger", LM: "left middle finger",
    LI: "left index finger", RI: "right index finger", RM: "right middle finger",
    RR: "right ring finger", RP: "right pinky", TH: "thumb", NO: "",
}
FINGER_SHORT = {
    LP: "pinky", LR: "ring", LM: "middle", LI: "index",
    RI: "index", RM: "middle", RR: "ring", RP: "pinky", TH: "thumb", NO: "",
}
LEFT = frozenset({LP, LR, LM, LI})
RIGHT = frozenset({RI, RM, RR, RP})
HOME = {LP: "a", LR: "s", LM: "d", LI: "f", RI: "j", RM: "k", RR: "l", RP: "ö"}

# Dead keys on the Mac German layout: they wait for the next key.
DEAD = frozenset("^´`~")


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
    opt: str = ""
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

    @property
    def finger(self) -> str:
        return self.key.finger

    @property
    def dead(self) -> bool:
        return self.char in DEAD

    def modifiers(self) -> List[Key]:
        """Modifier keys to hold. Always on the opposite hand."""
        left = self.key.finger in LEFT
        mods = []
        if self.shift:
            mods.append(KEYS["shift_r" if left else "shift_l"])
        if self.opt:
            mods.append(KEYS["opt_r" if left else "opt_l"])
        return mods


# (base, shift, option, option+shift, finger) per row; x = row start + index
_CHAR_ROWS: List[Tuple[int, float, list]] = [
    (0, 0.0, [
        ("^", "°", "", "", LP), ("1", "!", "", "", LP), ("2", '"', "", "", LR),
        ("3", "§", "", "", LM), ("4", "$", "", "", LI), ("5", "%", "[", "", LI),
        ("6", "&", "]", "", RI), ("7", "/", "|", "\\", RI), ("8", "(", "{", "", RM),
        ("9", ")", "}", "", RR), ("0", "=", "", "", RP), ("ß", "?", "", "", RP),
        ("´", "`", "", "", RP),
    ]),
    (1, 1.5, [
        ("q", "Q", "", "", LP), ("w", "W", "", "", LR), ("e", "E", "€", "", LM),
        ("r", "R", "", "", LI), ("t", "T", "", "", LI), ("z", "Z", "", "", RI),
        ("u", "U", "", "", RI), ("i", "I", "", "", RM), ("o", "O", "", "", RR),
        ("p", "P", "", "", RP), ("ü", "Ü", "", "", RP), ("+", "*", "", "", RP),
    ]),
    (2, 1.75, [
        ("a", "A", "", "", LP), ("s", "S", "", "", LR), ("d", "D", "", "", LM),
        ("f", "F", "", "", LI), ("g", "G", "", "", LI), ("h", "H", "", "", RI),
        ("j", "J", "", "", RI), ("k", "K", "", "", RM), ("l", "L", "@", "", RR),
        ("ö", "Ö", "", "", RP), ("ä", "Ä", "", "", RP), ("#", "'", "", "", RP),
    ]),
    (3, 1.25, [
        ("<", ">", "", "", LP), ("y", "Y", "", "", LP), ("x", "X", "", "", LR),
        ("c", "C", "", "", LM), ("v", "V", "", "", LI), ("b", "B", "", "", LI),
        ("n", "N", "~", "", RI), ("m", "M", "", "", RI), (",", ";", "", "", RM),
        (".", ":", "", "", RR), ("-", "_", "", "", RP),
    ]),
]

# id, label, finger, row, x, width
_SPECIAL = [
    ("backspace", "⌫", RP, 0, 13.0, 2.0),
    ("tab", "⇥", LP, 1, 0.0, 1.5),
    ("enter", "⏎", RP, 1, 13.5, 1.5),
    ("caps", "⇪", LP, 2, 0.0, 1.75),
    ("enter2", "", RP, 2, 13.75, 1.25),
    ("shift_l", "⇧", LP, 3, 0.0, 1.25),
    ("shift_r", "⇧", RP, 3, 12.25, 2.75),
    ("fn", "fn", NO, 4, 0.0, 1.0),
    ("ctrl", "⌃", NO, 4, 1.0, 1.0),
    ("opt_l", "⌥", TH, 4, 2.0, 1.0),
    ("cmd_l", "⌘", NO, 4, 3.0, 1.25),
    ("space", "", TH, 4, 4.25, 5.5),
    ("cmd_r", "⌘", NO, 4, 9.75, 1.25),
    ("opt_r", "⌥", TH, 4, 11.0, 1.0),
    ("left", "◂", NO, 4, 12.0, 1.0),
    ("updown", "▴▾", NO, 4, 13.0, 1.0),
    ("right", "▸", NO, 4, 14.0, 1.0),
]

KEY_LIST: List[Key] = []
for _row, _x0, _keys in _CHAR_ROWS:
    for _i, (_b, _s, _o, _os, _f) in enumerate(_keys):
        KEY_LIST.append(Key(_b, _b, _f, _row, _x0 + _i, 1.0, _b, _s, _o, _os))
for _id, _label, _f, _row, _x, _w in _SPECIAL:
    KEY_LIST.append(Key(_id, _label, _f, _row, _x, _w))
KEYS: Dict[str, Key] = {k.id: k for k in KEY_LIST}

CHARMAP: Dict[str, Stroke] = {" ": Stroke(" ", KEYS["space"])}
for _k in KEY_LIST:
    for _ch, _sh, _op in ((_k.base, False, False), (_k.shift, True, False),
                          (_k.opt, False, True), (_k.opt_shift, True, True)):
        if _ch and _ch not in CHARMAP:
            CHARMAP[_ch] = Stroke(_ch, _k, _sh, _op)

TYPEABLE = frozenset(CHARMAP)

# Terminals with "Option as Meta" send ESC + key instead of the ⌥ character.
META_MAP: Dict[str, str] = {}
for _k in KEY_LIST:
    if _k.opt:
        META_MAP[_k.base] = _k.opt
    if _k.opt_shift:
        META_MAP[_k.shift] = _k.opt_shift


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
    side = "left" if mod.id.endswith("_l") else "right"
    if mod.id.startswith("shift"):
        return f"⇧ {side}", f"{side} pinky"
    return f"⌥ {side}", f"{side} thumb"


# Text import ------------------------------------------------------------
_REPLACE = {
    "“": '"', "”": '"', "„": '"', "‟": '"', "«": '"', "»": '"',
    "‘": "'", "’": "'", "‚": "'", "‹": "'", "›": "'",
    "`": "'", "´": "'",
    "–": "-", "—": "-", "‐": "-", "‑": "-", "−": "-",
    "…": "...", "•": "-", "·": ".", "×": "x", "ẞ": "SS",
}


def normalize_text(text: str) -> Tuple[str, int]:
    """Make arbitrary text typeable on this layout.

    Typographic quotes and dashes become their keyboard versions, accents that
    the layout has no key for are stripped (é -> e), everything else that
    cannot be typed is dropped. Returns (text, number of dropped characters).
    """
    out: List[str] = []
    dropped = 0
    for ch in unicodedata.normalize("NFC", text):
        if ch.isspace():
            out.append(" ")
            continue
        for c in _REPLACE.get(ch, ch):
            if c in TYPEABLE:
                out.append(c)
                continue
            base = "".join(b for b in unicodedata.normalize("NFKD", c)
                           if not unicodedata.combining(b))
            if base and all(b in TYPEABLE and b not in "´`" for b in base):
                out.append(base)
            else:
                dropped += 1
    return " ".join("".join(out).split()), dropped
