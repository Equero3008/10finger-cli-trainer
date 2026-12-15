"""Practice text generation for lessons, smart practice and speed tests.

Every generated text uses only the characters a lesson allows. Early lessons
have almost no real words, so a small Markov model trained on the word lists
invents pronounceable pseudo-words from the allowed letters.
"""
from __future__ import annotations

import random
import re
from collections import Counter, defaultdict, deque
from functools import lru_cache
from typing import Dict, FrozenSet, Iterable, List, Optional, Sequence, Tuple

from . import corpus, layout

LOWER = frozenset("abcdefghijklmnopqrstuvwxyzäöüß")
UPPER = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÜ")
DIGITS = frozenset("0123456789")
MATH_LETTERS = "xyabnkt"

_PH = re.compile(r"\{([wWndx])\}")  # {w} word, {W} Capitalised word, {n} number, {d} digit, {x} letter

NUMBER_TEMPLATES: Sequence[str] = (
    "{n}", "{n}", "{n}", "{n}",
    "{d}{d}.{d}{d}.{d}{d}{d}{d}", "{d}{d}:{d}{d}", "{n},{d}{d}", "{n}.{d}{d}{d}",
    "{n} km", "{n} kg", "{n} cm", "{n} min", "{n} m",
)

# Templates are only used when every literal character is allowed.
# Dead keys (^ ~) are always followed by a character they cannot combine with.
_PAREN = ("({w})", "{w}({x})", "({n})", "f({x})", "({w} {w})")
_SQUARE = ("[{n}]", "{w}[{d}]", "[{x}, {x}]", "[{w}]", "{x}[{x}]")
_CURLY = ("{{w}}", "{{x}: {n}}", "{x}_{{d}}", "\\{w}{{x}}")
SYMBOL_TEMPLATES: Dict[str, Sequence[str]] = {
    "(": _PAREN, ")": _PAREN,
    "/": ("{w}/{w}", "{n}/{n}", "km/h", "m/s", "{x}/{d}"),
    "=": ("{x} = {n}", "{x}={n}", "{x} = {x}", "{w} = {w}"),
    "!": ("{W}!", "{w}!"),
    '"': ('"{w}"', '"{W} {w}"'),
    "&": ("{W} & {W}", "{w} & {w}", "{x}&{x}"),
    "%": ("{n} %", "{n}%"),
    "+": ("{n} + {n}", "{x} + {x}", "{x}+{d}", "{w}+{w}"),
    "*": ("{n} * {n}", "{x}*{x}", "*{w}*", "{n}*{x}"),
    "#": ("#{w}", "#{n}"),
    "'": ("'{w}'", "{w}'s"),
    "<": ("{x} < {n}", "<{w}>", "{n} < {n}", "<{x}>"),
    ">": ("{x} > {n}", "<{w}>", "->", "{n} > {n}", "=>"),
    "_": ("{w}_{w}", "_{w}", "{x}_{d}", "__{w}__"),
    "§": ("§ {n}", "§{n}", "§§ {n}"),
    "$": ("{n} $", "${n}", "${x}", "$ {w}"),
    "@": ("{w}@{w}.de", "@{w}", "{w}.{w}@tum.de", "{w}@{w}.com"),
    "€": ("{n} €", "{n},{d}{d} €", "€ {n}", "{n} € {w}"),
    "[": _SQUARE, "]": _SQUARE,
    "{": _CURLY, "}": _CURLY,
    "|": ("|{x}|", "{w} | {w}", "{x} || {x}", "|{n}|"),
    "\\": ("\\{w}", "\\frac{{d}}{{d}}", "\\{w}{{x}}"),
    "~": ("~/{w}", "~{n}", "~/{w}/{w}"),
    "^": ("{x}^{d}", "{x}^{{n}}", "{n}^{d}", "e^{{x}}"),
    ":": ("{W}: {w}", "{d}{d}:{d}{d}", "{w}:"),
    ";": ("{w};", "{w}; {w}"),
    "?": ("{W}?", "{w}?"),
    "-": ("{w}-{w}", "-{n}", "{W}-{W}"),
    "`": ("`{w}`", "`{w}()`", "`{x}`"),
}


class Markov:
    """Letter trigram model for pseudo-words restricted to allowed letters."""

    def __init__(self, vocab: Iterable[str]):
        self.tri: Dict[str, Counter] = defaultdict(Counter)
        self.bi: Dict[str, Counter] = defaultdict(Counter)
        for word in vocab:
            w = word.lower()
            if len(w) < 2 or not set(w) <= LOWER:
                continue
            s = "^^" + w + "$"
            for i in range(2, len(s)):
                self.tri[s[i - 2:i]][s[i]] += 1
                self.bi[s[i - 1]][s[i]] += 1

    def word(self, letters: Sequence[str], rng: random.Random,
             focus: FrozenSet[str] = frozenset(), lo: int = 2, hi: int = 7,
             first: str = "") -> str:
        letters = sorted(letters)
        if not letters:
            return ""
        w = first
        for _ in range(6):
            w = first
            while len(w) < hi:
                ctx = ("^^" + w)[-2:]
                tri = self.tri.get(ctx, {})
                bi = self.bi.get(ctx[-1], {})
                opts = letters + (["$"] if len(w) >= lo else [])
                t_tot = sum(tri.get(c, 0) for c in opts)
                b_tot = sum(bi.get(c, 0) for c in opts)
                weights = []
                for c in opts:
                    p = 0.05 / len(opts)
                    if t_tot:
                        p += 0.7 * tri.get(c, 0) / t_tot
                    if b_tot:
                        p += 0.25 * bi.get(c, 0) / b_tot
                    if c == "$":
                        p *= 1.0 + 0.6 * (len(w) - lo)
                    elif c in focus:
                        p *= 2.0
                    if len(w) >= 2 and c == w[-1] == w[-2]:
                        p = 0.0
                    weights.append(p)
                c = rng.choices(opts, weights)[0]
                if c == "$":
                    break
                w += c
            if not focus or any(ch in focus for ch in w):
                return w
        return w


@lru_cache(maxsize=4)
def _markov(langs: Tuple[str, ...]) -> Markov:
    return Markov(w for lang in langs for w in corpus.words(lang))


class _Ctx:
    """Everything the token generators need to know about one text."""

    def __init__(self, gen: "Generator", chars: FrozenSet[str], focus: FrozenSet[str], p_focus: float):
        self.chars = chars
        self.focus = focus
        self.p_focus = p_focus
        self.letters = sorted(chars & LOWER)
        self.focus_letters = focus & LOWER
        self.cap_focus = sorted(focus & UPPER)
        self.cap_deck: List[str] = []
        self.caps = bool(chars & UPPER)
        self.digits = sorted(chars & DIGITS)
        self.focus_digits = sorted(focus & DIGITS)
        self.xletters = [x for x in MATH_LETTERS if x in chars]
        self.pool = gen.pool(chars)
        word_focus = focus & (LOWER | UPPER)
        self.focus_pool = [w for w in self.pool if any(c in word_focus for c in w)]
        missing = {c for c in self.focus_letters if not any(c in w for w in self.focus_pool)}
        if missing and "de" not in gen.langs:  # e.g. umlauts while practising in English
            self.focus_pool += [w for w in gen.pool(chars, "de") if any(c in missing for c in w)]
        self.by_initial: Dict[str, List[str]] = defaultdict(list)
        for w in self.pool:
            self.by_initial[w[0].lower()].append(w)


class Generator:
    def __init__(self, language: str = "de", seed: Optional[int] = None):
        self.rng = random.Random(seed)
        self.language = language if language in ("de", "en", "mix") else "de"
        self.langs: Tuple[str, ...] = ("de", "en") if self.language == "mix" else (self.language,)
        self.vocab = tuple(dict.fromkeys(w for lang in self.langs for w in corpus.words(lang)))
        self.markov = _markov(self.langs)
        self.templates: Dict[str, Tuple[str, ...]] = dict(SYMBOL_TEMPLATES)
        self.templates["'"] = tuple(SYMBOL_TEMPLATES["'"]) + \
            (("geht's", "gibt's") if "de" in self.langs else ()) + \
            (("it's", "don't", "I'm") if "en" in self.langs else ())
        self._pools: Dict[Tuple[FrozenSet[str], Optional[str]], List[str]] = {}
        self._recent: deque = deque(maxlen=6)

    # Word pools -----------------------------------------------------------
    def pool(self, chars: FrozenSet[str], lang: Optional[str] = None) -> List[str]:
        """Real words typeable with `chars` (lowercased if capitals are missing)."""
        key = (chars, lang)
        if key not in self._pools:
            vocab = corpus.words(lang) if lang else self.vocab
            out: List[str] = []
            seen = set()
            for w in vocab:
                if set(w) <= chars:
                    form = w
                elif set(w.lower()) <= chars:
                    form = w.lower()
                else:
                    continue
                if form not in seen:
                    seen.add(form)
                    out.append(form)
            self._pools[key] = out
        return self._pools[key]

    # Tokens ---------------------------------------------------------------
    def _word(self, c: _Ctx) -> str:
        rng = self.rng
        use_focus = bool(c.focus_letters or c.cap_focus) and rng.random() < c.p_focus
        pool = c.focus_pool if use_focus and c.focus_pool else c.pool
        p_real = min(0.9, len(pool) / 40.0)
        w = ""
        for _ in range(5):
            if pool and rng.random() < p_real:
                w = rng.choice(pool)
            else:
                w = self.markov.word(c.letters, rng, c.focus_letters if use_focus else frozenset())
            if w and w not in self._recent:
                break
        self._recent.append(w)
        return w

    def _cap_focus_word(self, c: _Ctx) -> str:
        if not c.cap_deck:  # deal capitals like cards so each comes up evenly
            c.cap_deck = list(c.cap_focus)
            self.rng.shuffle(c.cap_deck)
        cap = c.cap_deck.pop()
        cands = c.by_initial.get(cap.lower(), [])
        if cands and self.rng.random() < 0.8:
            w = self.rng.choice(cands)
        else:
            w = self.markov.word(c.letters, self.rng, first=cap.lower()) if cap.lower() in c.chars else cap.lower()
        return cap + w[1:]

    @staticmethod
    def _capitalize(tok: str, chars: FrozenSet[str]) -> str:
        if tok and tok[0] in LOWER and tok[0] != "ß" and tok[0].upper() in chars:
            return tok[0].upper() + tok[1:]
        return tok

    def _digits(self, c: _Ctx, k: int) -> str:
        rng = self.rng
        out = ""
        for i in range(k):
            pool = c.focus_digits if c.focus_digits and rng.random() < 0.6 else c.digits
            d = rng.choice(pool)
            if i == 0 and k > 1 and d == "0" and len(c.digits) > 1:
                d = rng.choice([x for x in c.digits if x != "0"])
            out += d
        return out

    def _fill(self, tpl: str, c: _Ctx) -> Optional[str]:
        literal = _PH.sub("", tpl)
        if not set(literal) <= c.chars:
            return None
        kinds = set(_PH.findall(tpl))
        if kinds & {"n", "d"} and not c.digits:
            return None
        if "x" in kinds and not c.xletters:
            return None

        def sub(m: "re.Match") -> str:
            k = m.group(1)
            if k == "w":
                return self._word(c)
            if k == "W":
                return self._capitalize(self._word(c), c.chars)
            if k == "n":
                return self._digits(c, self.rng.choice((1, 2, 2, 3, 3, 4)))
            if k == "d":
                return self._digits(c, 1)
            return self.rng.choice(c.xletters)

        return _PH.sub(sub, tpl)

    def _template(self, sym: str, c: _Ctx) -> Optional[str]:
        tpls = list(self.templates.get(sym, ()))
        self.rng.shuffle(tpls)
        for tpl in tpls:
            tok = self._fill(tpl, c)
            if tok:
                return tok
        return None

    def _number(self, c: _Ctx) -> str:
        tpls = list(NUMBER_TEMPLATES)
        self.rng.shuffle(tpls)
        for tpl in tpls:
            tok = self._fill(tpl, c)
            if tok:
                return tok
        return self._digits(c, 2)

    # Texts ----------------------------------------------------------------
    def drill(self, focus: Iterable[str], chars: FrozenSet[str], length: int) -> str:
        """Classic key drills: 'ded kik eed', 'f4f', 'Aa Aaa'."""
        rng = self.rng
        focus = sorted(set(focus) & set(chars))
        groups: List[str] = []
        first_round: List[str] = []  # one group per key, so every new key shows up
        for ch in focus:
            st = layout.stroke(ch)
            if st is None:
                continue
            home = layout.HOME.get(st.finger)
            if st.dead:
                follow = [d for d in "23" if d in chars] + (["/"] if "/" in chars else [])
                own = [ch + f for f in follow]
            elif ch in UPPER:
                lo = ch.lower()
                own = [ch + lo, ch + lo + lo]
            elif home and home in chars and home != ch:
                own = [home + ch + home, ch + ch + home, home + ch + ch]
            else:
                own = [ch * 3, ch * 2]
            if own:
                first_round.append(rng.choice(own))
                groups += own
        combo = [ch for ch in focus if not (layout.stroke(ch) and layout.stroke(ch).dead)]
        if len(combo) >= 2:
            for _ in range(2 * len(combo)):
                groups.append("".join(rng.choice(combo) for _ in range(rng.randint(2, 3))))
        if not groups:
            return ""
        rng.shuffle(first_round)
        out: List[str] = list(first_round)
        n = sum(len(g) + 1 for g in out)
        while n < length:
            batch = groups[:]
            rng.shuffle(batch)
            for g in batch:
                out.append(g)
                n += len(g) + 1
                if n >= length:
                    break
        return " ".join(out)

    def stream(self, chars: Iterable[str], focus: Iterable[str] = (), length: int = 200,
               numbers: Optional[float] = None, symbols: Optional[float] = None,
               p_focus: float = 0.65) -> str:
        """Words with punctuation, numbers and symbols mixed in as allowed."""
        rng = self.rng
        chars = frozenset(chars)
        focus = frozenset(focus) & chars
        c = _Ctx(self, chars, focus, p_focus)
        sym_focus = [s for s in sorted(focus) if s in SYMBOL_TEMPLATES and s not in ",."]
        sym_known = [s for s in sorted(chars) if s in SYMBOL_TEMPLATES and s not in ",." and s not in focus]
        p_num = numbers if numbers is not None else (0.4 if c.focus_digits else (0.05 if c.digits else 0.0))
        p_sym = symbols if symbols is not None else (0.45 if sym_focus else (0.05 if sym_known else 0.0))
        period, comma = "." in chars, "," in chars
        p_comma = 0.3 if "," in focus else 0.07
        sent_lo, sent_hi = (2, 5) if "." in focus else (4, 9)

        out: List[str] = []
        n = 0
        cap_next = c.caps and period
        in_sentence, sent_len = 0, rng.randint(sent_lo, sent_hi)
        misses = 0
        while n < length and misses < 50:
            r = rng.random()
            tok: Optional[str] = None
            if c.digits and r < p_num:
                tok = self._number(c)
            elif (sym_focus or sym_known) and r < p_num + p_sym:
                if sym_focus and (not sym_known or rng.random() < 0.85):
                    sym = rng.choice(sym_focus)
                else:
                    sym = rng.choice(sym_known)
                tok = self._template(sym, c)
            if not tok:
                if c.cap_focus and rng.random() < (0.7 if len(c.cap_focus) > 4 else 0.5):
                    tok = self._cap_focus_word(c)
                else:
                    tok = self._word(c)
            if not tok:
                misses += 1
                continue
            if cap_next:
                tok = self._capitalize(tok, chars)
                cap_next = False
            in_sentence += 1
            if period and in_sentence >= sent_len and tok[-1].isalnum():
                end = "."
                if "?" in chars and rng.random() < (0.35 if "?" in focus else 0.1):
                    end = "?"
                elif "!" in chars and rng.random() < (0.35 if "!" in focus else 0.06):
                    end = "!"
                tok += end
                cap_next = c.caps
                in_sentence, sent_len = 0, rng.randint(sent_lo, sent_hi)
            elif comma and in_sentence > 1 and tok[-1].isalnum() and rng.random() < p_comma:
                tok += ","
            out.append(tok)
            n += len(tok) + 1
        return " ".join(out)

    def lines(self, sources: Sequence[str], chars: FrozenSet[str], length: int) -> str:
        """Real sentences/snippets from zehn/data that use only `chars`."""
        pool = [s for src in sources for s in corpus.lines(src) if set(s) <= chars]
        self.rng.shuffle(pool)
        out: List[str] = []
        n = 0
        for s in pool:
            out.append(s)
            n += len(s) + 1
            if n >= length:
                break
        text = " ".join(out)
        if n < length // 2:
            text = (text + " " + self.stream(chars, (), length - n)).strip()
        return text

    def sentence_sources(self) -> Tuple[str, ...]:
        return {"de": ("de",), "en": ("en",)}.get(self.language, ("de", "en"))

    def lesson_text(self, lesson, length: int) -> str:
        chars = lesson.chars
        if lesson.kind == "new":
            focus = frozenset(lesson.new)
            share = 0.2 if len(focus) > 4 else 0.35
            drill = self.drill(focus, chars, int(length * share))
            rest = self.stream(chars, focus, max(40, length - len(drill) - 1))
            text = f"{drill} {rest}" if drill else rest
        elif lesson.kind == "review":
            if lesson.sentences:
                text = self.lines(self.sentence_sources(), chars, length)
            else:
                text = self.stream(chars, (), length, numbers=lesson.numbers or None)
        else:
            text = self.lines((lesson.source,), chars, length)
        return clean(text, chars)

    def smart_text(self, chars: FrozenSet[str], weak: Sequence[str], length: int) -> str:
        focus = frozenset(weak) & chars
        drill = self.drill(focus, chars, int(length * 0.2)) if focus else ""
        rest = self.stream(chars, focus, length - len(drill), p_focus=0.8)
        return clean(f"{drill} {rest}", chars)

    def test_text(self, length: int) -> str:
        words = [w.lower() for lang in self.langs for w in corpus.words(lang)[:220]]
        words = [w for w in words if set(w) <= layout.TYPEABLE]
        out: List[str] = []
        n = 0
        while n < length:
            w = self.rng.choice(words)
            if w in self._recent:
                continue
            self._recent.append(w)
            out.append(w)
            n += len(w) + 1
        return " ".join(out)


def clean(text: str, chars: FrozenSet[str]) -> str:
    """Last line of defence: allowed characters only, single spaces."""
    return " ".join("".join(ch for ch in text if ch in chars or ch == " ").split())
