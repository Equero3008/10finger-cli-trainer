"""The course: short lessons from the home row to code and real text.

Each layout family has its own course (QWERTZ: Apple German / German PC,
QWERTY: US). The course of the active layout is exposed as LESSONS, STAGES,
BY_KEY and ALL_CHARS; switch with use().
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, FrozenSet, List, Optional, Tuple

from . import layout

# Stage = (name, target wpm, [(key, title, new chars, kind, note[, extras])])
# kind: new = introduces keys, review = mixes what is known,
#       text/code = real sentences or snippets from zehn/data.

def _home_row(prefix: str, rp: str) -> tuple:
    up = rp.upper() if rp.isalpha() else rp
    rp_name = rp.upper() if rp.isalpha() else "the semicolon"
    return ("Home row · Grundreihe" if prefix == "" else "Home row", 10, [
        (f"{prefix}home-fj", "F J — anchor keys", "fj", "new",
         "Put your left index finger on F and your right index finger on J — feel the small bumps. "
         f"The other fingers rest on A S D and K L {up}, thumbs hover over the space bar. "
         "Press space with whichever thumb feels natural."),
        (f"{prefix}home-dk", "D K — middle fingers", "dk", "new",
         "Middle fingers rest on D and K. The index fingers stay on F and J even when "
         "they have nothing to do."),
        (f"{prefix}home-sl", "S L — ring fingers", "sl", "new",
         "Ring fingers on S and L. Keep the fingers curved, as if holding a small ball."),
        (f"{prefix}home-a{rp}", f"A {up} — pinkies", "a" + rp, "new",
         f"Pinkies on A and {rp_name}. Now every finger has its home key: A S D F · J K L {up}."),
        (f"{prefix}home-review", "Home row review", "", "review",
         "All eight home keys. Aim for an even rhythm rather than fast bursts."),
        (f"{prefix}home-gh", "G H — index fingers sideways", "gh", "new",
         "Index fingers stretch inwards: left index from F to G, right index from J to H. "
         "Go back home right after the stroke."),
        (f"{prefix}home-words", "Home row words", "", "review",
         "Words and syllables from the home row. Don't look down — the bumps on F and J "
         "tell you where you are."),
    ])


def _numbers(prefix: str, rp: str) -> tuple:
    up = rp.upper() if rp.isalpha() else rp
    return ("Numbers · Zahlenreihe" if prefix == "" else "Numbers", 13, [
        (f"{prefix}num-47", "4 7 — index fingers", "47", "new",
         "The number row is two rows up. 4: left index, up and slightly left from F. "
         "7: right index, up and left from J."),
        (f"{prefix}num-56", "5 6 — index fingers inward", "56", "new",
         "5 is the left index (above R/T), 6 the right index — a long reach up-left from J."),
        (f"{prefix}num-38", "3 8 — middle fingers", "38", "new",
         "Middle fingers reach two rows up: D to 3, K to 8."),
        (f"{prefix}num-29", "2 9 — ring fingers", "29", "new",
         "Ring fingers reach two rows up: S to 2, L to 9."),
        (f"{prefix}num-10", "1 0 — pinkies", "10", "new",
         f"Pinkies reach two rows up: A to 1, {up} to 0."),
        (f"{prefix}num-review", "Numbers in text", "", "review",
         "Dates, times, prices and measurements mixed into text.", {"numbers": 0.3}),
    ])


_QWERTZ_TOP = ("Top row · Oberreihe", 13, [
    ("top-ei", "E I — middle fingers up", "ei", "new",
     "Reach straight up: D to E and K to I. The other fingers stay on the home row."),
    ("top-ru", "R U — index fingers up", "ru", "new",
     "Left index from F up to R, right index from J up to U."),
    ("top-review", "Review: E I R U", "", "review",
     "Everything so far. Slow down for the new reaches instead of rushing the easy keys."),
    ("top-tz", "T Z — index fingers up and in", "tz", "new",
     "T: left index, up and to the right. Z: right index, up and to the left. "
     "On QWERTZ the Z sits where QWERTY has its Y."),
    ("top-wo", "W O — ring fingers up", "wo", "new", "Ring fingers reach up: S to W, L to O."),
    ("top-qp", "Q P — pinkies up", "qp", "new",
     "Left pinky from A up to Q. Right pinky from Ö up and slightly left to P."),
    ("top-üä", "Ü Ä — right pinky", "üä", "new",
     "Both belong to the right pinky: Ü is up and right of Ö, Ä directly right of Ö. "
     "Keep J K L anchored while the pinky travels."),
    ("top-words", "Top row words", "", "review", "Real words from the home and top rows."),
])

_QWERTZ_BOTTOM = ("Bottom row · Unterreihe", 15, [
    ("bot-vm", "V M — index fingers down", "vm", "new",
     "Curl down: left index from F to V, right index from J to M."),
    ("bot-c,", "C , — middle fingers down", "c,", "new",
     "Left middle from D to C, right middle from K to the comma."),
    ("bot-nb", "N B — index fingers down and in", "nb", "new",
     "B belongs to the LEFT index (down-right from F), N to the RIGHT index "
     "(down-left from J). Self-taught typists often mix these up."),
    ("bot-x.", "X . — ring fingers down", "x.", "new",
     "Left ring from S to X, right ring from L to the period."),
    ("bot-y-", "Y - — pinkies down", "y-", "new",
     "Left pinky from A down to Y (right of the < key). Right pinky from Ö down to the hyphen."),
    ("bot-ß", "ß — right pinky, number row", "ß", "new",
     "ß sits two rows above Ö, right of the 0. Stretch the right pinky up, tap, come back."),
    ("bot-words", "All letters", "", "review",
     "Every letter of the alphabet in real words, still lowercase."),
])

_QWERTZ_CAPS = ("Capitals & punctuation · Großschreibung", 15, [
    ("cap-left", "Capitals: left-hand letters", "QWERTASDFGYXCVB", "new",
     "Capitals of left-hand letters use the RIGHT Shift, pressed with the right pinky. "
     "Hold Shift, tap the letter, release. Never Shift and letter with the same hand."),
    ("cap-right", "Capitals: right-hand letters", "ZUIOPÜHJKLÖÄNM", "new",
     "Capitals of right-hand letters use the LEFT Shift (left pinky). From now on German "
     "nouns appear capitalised."),
    ("cap-sentences", "Sentences", "", "review",
     "Real sentences with capitals, commas and periods.", {"sentences": True}),
    ("cap-punct", ": ; ? — shifted punctuation", ":;?", "new",
     ": is ⇧ + period, ; is ⇧ + comma, ? is ⇧ + ß. All on the right hand, so the "
     "LEFT Shift does the work."),
])

_QWERTZ_SYMBOLS = ("Symbols · Sonderzeichen", 11, [
    ("sym-math", "( ) / = — maths", "()/=", "new",
     "( = ⇧8, ) = ⇧9, / = ⇧7, = = ⇧0. All on the right hand, so hold the LEFT Shift."),
    ("sym-shift", "! \" & % — shifted numbers", "!\"&%", "new",
     "! = ⇧1 and \" = ⇧2, % = ⇧5: left hand, RIGHT Shift. & = ⇧6: right hand, LEFT Shift."),
    ("sym-plus", "+ * # ' — right pinky", "+*#'", "new",
     "+ sits right of Ü, # right of Ä. * = ⇧+ and ' = ⇧#. Right pinky, left Shift."),
    ("sym-misc", "< > _ § $", "<>_§$", "new",
     "< > is the extra ISO key left of Y (left pinky; > needs the right Shift). "
     "_ = ⇧-, § = ⇧3, $ = ⇧4."),
])

_QWERTZ_MAC_THIRD = ("Mac ⌥ keys · Option", 10, [
    ("opt-at", "@ € — ⌥L and ⌥E", "@€", "new",
     "On a Mac, @ is ⌥L and € is ⌥E. Hold ⌥ with the thumb of the other hand: left ⌥ "
     "for @, right ⌥ for €."),
    ("opt-brackets", "[ ] { } — brackets", "[]{}", "new",
     "[ = ⌥5, ] = ⌥6, { = ⌥8, } = ⌥9. ⌥5 takes the right ⌥, the others the left ⌥."),
    ("opt-misc", "| \\ ~ ^", "|\\~^", "new",
     "| = ⌥7, \\ = ⌥⇧7, ~ = ⌥N, ^ = the key left of 1. ~ and ^ are dead keys: they "
     "appear together with the next key. Press Space to get the bare symbol."),
    ("opt-code", "Code & LaTeX", "", "code",
     "Python, LaTeX and shell snippets: everything comes together.", {"source": "code"}),
])

_QWERTZ_PC_THIRD = ("AltGr keys · Alt Gr", 10, [
    ("alt-at", "@ € — AltGr+Q and AltGr+E", "@€", "new",
     "On a PC keyboard, @ is AltGr+Q and € is AltGr+E. AltGr sits right of the space bar: "
     "hold it with the right thumb and type the letter with its usual finger."),
    ("alt-brackets", "{ [ ] } — AltGr+7 8 9 0", "{[]}", "new",
     "{ = AltGr+7, [ = AltGr+8, ] = AltGr+9, } = AltGr+0. Right thumb on AltGr, the number "
     "with its usual finger."),
    ("alt-misc", "\\ | ~ ^", "\\|~^", "new",
     "\\ = AltGr+ß, | = AltGr+< (left pinky), ~ = AltGr++, ^ = the key left of 1. ^ is a dead "
     "key: it appears together with the next key. Press Space to get it alone."),
    ("alt-code", "Code & LaTeX", "", "code",
     "Python, LaTeX and shell snippets: everything comes together.", {"source": "code"}),
])

_QWERTZ_TEXT = ("Real text · Texte", 20, [
    ("txt-pangrams", "Pangrams", "", "text",
     "Sentences that use every letter of the alphabet.", {"source": "pangrams"}),
    ("txt-de", "Deutsche Sätze", "", "text", "Everyday German sentences.", {"source": "de"}),
    ("txt-fach", "Fachtexte", "", "text",
     "Engineering German: mechanics, thermodynamics, electrical engineering, chemistry, "
     "maths, computer science.", {"source": "fach"}),
    ("txt-en", "English sentences", "", "text", "Everyday English sentences.", {"source": "en"}),
])

_QWERTY_SPEC = [
    _home_row("us-", ";"),
    ("Top row", 13, [
        ("us-top-ei", "E I — middle fingers up", "ei", "new",
         "Reach straight up: D to E and K to I. The other fingers stay on the home row."),
        ("us-top-ru", "R U — index fingers up", "ru", "new",
         "Left index from F up to R, right index from J up to U."),
        ("us-top-review", "Review: E I R U", "", "review",
         "Everything so far. Slow down for the new reaches instead of rushing the easy keys."),
        ("us-top-ty", "T Y — index fingers up and in", "ty", "new",
         "T: left index, up and to the right. Y: right index, up and to the left."),
        ("us-top-wo", "W O — ring fingers up", "wo", "new", "Ring fingers reach up: S to W, L to O."),
        ("us-top-qp", "Q P — pinkies up", "qp", "new",
         "Left pinky from A up to Q. Right pinky from ; up and slightly left to P."),
        ("us-top-words", "Top row words", "", "review", "Real words from the home and top rows."),
    ]),
    ("Bottom row", 15, [
        ("us-bot-vm", "V M — index fingers down", "vm", "new",
         "Curl down: left index from F to V, right index from J to M."),
        ("us-bot-c,", "C , — middle fingers down", "c,", "new",
         "Left middle from D to C, right middle from K to the comma."),
        ("us-bot-nb", "N B — index fingers down and in", "nb", "new",
         "B belongs to the LEFT index (down-right from F), N to the RIGHT index "
         "(down-left from J). Self-taught typists often mix these up."),
        ("us-bot-x.", "X . — ring fingers down", "x.", "new",
         "Left ring from S to X, right ring from L to the period."),
        ("us-bot-z/", "Z / — pinkies down", "z/", "new",
         "Left pinky from A down to Z, right pinky from ; down to the slash."),
        ("us-bot-quote", "' — apostrophe", "'", "new",
         "The apostrophe sits right of ;. The right pinky stretches sideways and comes back."),
        ("us-bot-words", "All letters", "", "review",
         "Every letter of the alphabet in real words, still lowercase."),
    ]),
    ("Capitals & punctuation", 15, [
        ("us-cap-left", "Capitals: left-hand letters", "QWERTASDFGZXCVB", "new",
         "Capitals of left-hand letters use the RIGHT Shift, pressed with the right pinky. "
         "Hold Shift, tap the letter, release. Never Shift and letter with the same hand."),
        ("us-cap-right", "Capitals: right-hand letters", "YUIOPHJKLNM", "new",
         "Capitals of right-hand letters use the LEFT Shift (left pinky)."),
        ("us-cap-sentences", "Sentences", "", "review",
         "Real sentences with capitals, commas and periods.", {"sentences": True}),
        ("us-cap-punct", ": ? \" — shifted punctuation", ":?\"", "new",
         ": is ⇧ + ;, ? is ⇧ + /, \" is ⇧ + '. All on the right hand, so the LEFT Shift does the work."),
    ]),
    _numbers("us-", ";"),
    ("Symbols", 11, [
        ("us-sym-math", "( ) - = — maths", "()-=", "new",
         "( = ⇧9 and ) = ⇧0: right hand, LEFT Shift. - and = are the two keys right of 0 "
         "(right pinky)."),
        ("us-sym-shift1", "! @ # $ — shifted numbers", "!@#$", "new",
         "⇧1 to ⇧4. All left-hand keys, so hold the RIGHT Shift."),
        ("us-sym-shift2", "% ^ & * — shifted numbers", "%^&*", "new",
         "% = ⇧5 (right Shift). ^ = ⇧6, & = ⇧7, * = ⇧8 (left Shift)."),
        ("us-sym-brackets", "[ ] { } \\ | — brackets", "[]{}\\|", "new",
         "[ and ] sit right of P, \\ right of them — all right pinky. With Shift they give { } |."),
        ("us-sym-misc", "_ + ` ~ < >", "_+`~<>", "new",
         "_ = ⇧-, + = ⇧=, ` and ~ share the key left of 1 (left pinky), < = ⇧ comma, > = ⇧ period."),
        ("us-code", "Code & LaTeX", "", "code",
         "Python, LaTeX and shell snippets: everything comes together.", {"source": "code"}),
    ]),
    ("Real text", 20, [
        ("us-txt-pangrams", "Pangrams", "", "text",
         "Sentences that use every letter of the alphabet.", {"source": "pangrams"}),
        ("us-txt-en", "English sentences", "", "text", "Everyday English sentences.", {"source": "en"}),
    ]),
]


def spec_for(lay: layout.Layout) -> list:
    if lay.family == "qwerty":
        return _QWERTY_SPEC
    third = _QWERTZ_MAC_THIRD if lay.platform == "mac" else _QWERTZ_PC_THIRD
    return [_home_row("", "ö"), _QWERTZ_TOP, _QWERTZ_BOTTOM, _QWERTZ_CAPS, _numbers("", "ö"),
            _QWERTZ_SYMBOLS, third, _QWERTZ_TEXT]


@dataclass(frozen=True)
class Lesson:
    index: int
    key: str
    stage: str
    title: str
    new: str
    chars: FrozenSet[str]
    kind: str
    target_wpm: float
    note: str
    source: str = ""
    numbers: float = 0.0
    sentences: bool = False

    @property
    def label(self) -> str:
        return f"Lesson {self.index} · {self.title}"


def build(lay: layout.Layout) -> Tuple[List[Lesson], List[str]]:
    lessons: List[Lesson] = []
    stages: List[str] = []
    chars = {" "}
    for stage, wpm, items in spec_for(lay):
        stages.append(stage)
        for item in items:
            key, title, new, kind, note = item[:5]
            extra = item[5] if len(item) > 5 else {}
            chars |= set(new)
            lessons.append(Lesson(len(lessons) + 1, key, stage, title, new,
                                  frozenset(chars), kind, wpm, note, **extra))
    return lessons, stages


LESSONS: List[Lesson] = []
STAGES: List[str] = []
BY_KEY: Dict[str, Lesson] = {}
ALL_CHARS: FrozenSet[str] = frozenset()


def use(layout_id: str) -> layout.Layout:
    """Activate a keyboard layout and its course."""
    global LESSONS, STAGES, BY_KEY, ALL_CHARS
    lay = layout.use(layout_id)
    LESSONS, STAGES = build(lay)
    BY_KEY = {lesson.key: lesson for lesson in LESSONS}
    ALL_CHARS = LESSONS[-1].chars
    return lay


use(layout.DEFAULT)


def by_stage(stage: str) -> List[Lesson]:
    return [lesson for lesson in LESSONS if lesson.stage == stage]


# Grading ------------------------------------------------------------------
# difficulty -> (speed multiplier, minimum accuracy for the first star)
DIFFICULTY = {"relaxed": (0.75, 93.0), "normal": (1.0, 95.0), "ambitious": (1.3, 96.5)}


@dataclass
class Grade:
    stars: int
    goals: List[Tuple[float, int]]  # (accuracy %, wpm) for 1, 2, 3 stars
    message: str

    @property
    def passed(self) -> bool:
        return self.stars >= 1


def goals(lesson: Lesson, difficulty: str) -> List[Tuple[float, int]]:
    mult, acc = DIFFICULTY.get(difficulty, DIFFICULTY["normal"])
    wpm = lesson.target_wpm * mult
    return [(acc, round(wpm)),
            (min(acc + 2.0, 99.0), round(wpm * 1.25)),
            (min(acc + 3.5, 99.0), round(wpm * 1.5))]


def grade(lesson: Lesson, wpm: float, acc: float, difficulty: str) -> Grade:
    g = goals(lesson, difficulty)
    stars = sum(1 for a, s in g if acc >= a and wpm >= s)
    if stars == 0:
        if acc < g[0][0]:
            msg = "Accuracy first: slow down until the mistakes become rare."
        else:
            msg = "Clean typing. Now let the rhythm get a little quicker."
    elif stars == 1:
        msg = "Passed. Repeat it once more for ★★, or move on."
    elif stars == 2:
        msg = "Solid. This lesson sits well."
    else:
        msg = "Mastered."
    return Grade(stars, g, msg)


# Progress helpers ---------------------------------------------------------
def stars_of(store, lesson: Lesson) -> int:
    return int(store.lesson_record(lesson.key).get("stars", 0))


def current(store) -> Optional[Lesson]:
    """First lesson not passed yet (None when the course is complete)."""
    for lesson in LESSONS:
        if stars_of(store, lesson) < 1:
            return lesson
    return None


def covered(store) -> Optional[Lesson]:
    """The furthest lesson you have completed at least once (passed or not).

    Its characters are the keys the course has introduced so far; nothing
    beyond it may show up in practice. None if no lesson was completed yet.
    """
    done = [lesson for lesson in LESSONS if store.lesson_record(lesson.key).get("attempts", 0) > 0]
    return done[-1] if done else None


def stars_total(store) -> int:
    return sum(stars_of(store, lesson) for lesson in LESSONS)


def passed_count(store) -> int:
    return sum(1 for lesson in LESSONS if stars_of(store, lesson) >= 1)
