"""One typing session: what was typed, how fast, which keys went wrong.

Pure logic, no terminal code, so it can be tested directly.
"""
from __future__ import annotations

import time
from collections import Counter, defaultdict
from typing import Dict, List, Optional, Tuple

IDLE_CAP = 5.0      # a longer pause counts as this many seconds (auto-pause)
LATENCY_CAP = 2.5   # ignore longer gaps when measuring per-key speed


class Session:
    """Modes: 'block' (a wrong key doesn't advance) or 'free' (Backspace fixes)."""

    def __init__(self, text: str, mode: str = "block", time_limit: Optional[float] = None,
                 idle_cap: Optional[float] = IDLE_CAP):
        if not text:
            raise ValueError("empty practice text")
        self.text = text
        self.mode = mode if mode in ("block", "free") else "block"
        self.time_limit = time_limit
        self.idle_cap = idle_cap
        self.pos = 0
        self.typed: List[Optional[str]] = [None] * len(text)
        self.err_pos: set = set()      # positions where a mistake happened
        self._tried: set = set()       # positions that had their first attempt
        self.strokes = 0
        self.wrong = 0
        self.started_at: Optional[float] = None
        self.last_at: Optional[float] = None
        self.active = 0.0
        self.done = False
        self._prev_ok = False
        self.wrong_streak = 0          # wrong keys in a row at the current position
        self.last_wrong: Optional[Tuple[str, float]] = None
        self.hits: Counter = Counter()
        self.misses: Counter = Counter()
        self.lat_sum: Dict[str, float] = defaultdict(float)
        self.lat_n: Counter = Counter()
        self.confusions: Counter = Counter()

    # Clock ----------------------------------------------------------------
    def _gap(self, now: float) -> float:
        gap = now - self.last_at
        return gap if self.idle_cap is None else min(gap, self.idle_cap)

    def _tick(self, now: float) -> Optional[float]:
        """Advance the clock to `now`; returns the raw gap since the last key."""
        if self.started_at is None:
            self.started_at = now
            self.last_at = now
            return None
        raw = now - self.last_at
        self.active += self._gap(now)
        self.last_at = now
        return raw

    def elapsed(self, now: Optional[float] = None) -> float:
        if self.started_at is None:
            return 0.0
        if self.done:
            return self.active
        now = time.monotonic() if now is None else now
        return self.active + max(0.0, self._gap(now))

    def idle(self, now: Optional[float] = None) -> float:
        if self.last_at is None:
            return 0.0
        return (time.monotonic() if now is None else now) - self.last_at

    def resume(self, now: Optional[float] = None) -> None:
        """After an explicit pause: don't count the paused time."""
        if self.last_at is not None and not self.done:
            self.last_at = time.monotonic() if now is None else now

    def check_time(self, now: Optional[float] = None) -> bool:
        if self.done or not self.time_limit or self.started_at is None:
            return self.done
        now = time.monotonic() if now is None else now
        if self.elapsed(now) >= self.time_limit:
            self.active = float(self.time_limit)
            self.last_at = now
            self.done = True
        return self.done

    # Input ----------------------------------------------------------------
    @property
    def expected(self) -> Optional[str]:
        return self.text[self.pos] if self.pos < len(self.text) else None

    def type(self, ch: str, now: Optional[float] = None) -> str:
        """Feed one typed character. Returns 'ok', 'wrong' or 'done'."""
        now = time.monotonic() if now is None else now
        if self.check_time(now) or self.done:
            return "done"
        gap = self._tick(now)
        exp = self.text[self.pos]
        first = self.pos not in self._tried
        self._tried.add(self.pos)
        self.strokes += 1
        ok = ch == exp
        if first:
            self.hits[exp] += 1
            if not ok:
                self.misses[exp] += 1
        if ok:
            if first and self._prev_ok and gap is not None and gap <= LATENCY_CAP:
                self.lat_sum[exp] += gap
                self.lat_n[exp] += 1
            self.typed[self.pos] = ch
            self.pos += 1
            self._prev_ok = True
            self.wrong_streak = 0
        else:
            self.wrong += 1
            self.err_pos.add(self.pos)
            self.confusions[exp + ch] += 1
            self.last_wrong = (ch, now)
            self._prev_ok = False
            if self.mode == "free":
                self.typed[self.pos] = ch
                self.pos += 1
            else:
                self.wrong_streak += 1
        if self.pos >= len(self.text):
            self.done = True
        return "ok" if ok else "wrong"

    def backspace(self, now: Optional[float] = None) -> bool:
        if self.mode != "free" or self.done or self.pos == 0:
            return False
        self._tick(time.monotonic() if now is None else now)
        self.pos -= 1
        self.typed[self.pos] = None
        self._prev_ok = False
        return True

    # Results --------------------------------------------------------------
    def correct_chars(self) -> int:
        if self.mode == "block":
            return self.pos
        return sum(1 for i in range(self.pos) if self.typed[i] == self.text[i])

    def wpm(self, now: Optional[float] = None) -> float:
        secs = self.elapsed(now)
        if secs < 1.0:
            return 0.0
        return self.correct_chars() / 5.0 / (secs / 60.0)

    def accuracy(self) -> float:
        if not self.strokes:
            return 100.0
        return 100.0 * (self.strokes - self.wrong) / self.strokes

    def summary(self) -> dict:
        secs = self.elapsed()
        correct = self.correct_chars()
        per_char = {}
        for ch in set(self.hits) | set(self.lat_n):
            per_char[ch] = [self.hits[ch], self.misses[ch],
                            round(self.lat_sum.get(ch, 0.0) * 1000), self.lat_n[ch]]
        return {
            "chars": self.pos,
            "correct": correct,
            "secs": round(secs, 2),
            "wpm": round(self.wpm(), 1),
            "cpm": round(correct / (secs / 60.0)) if secs >= 1 else 0,
            "acc": round(self.accuracy(), 1),
            "errors": self.wrong,
            "per_char": per_char,
            "confusions": dict(self.confusions),
        }
