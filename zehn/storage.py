"""Progress file: settings, lesson results, per-key statistics and history.

One JSON file, written atomically. An unreadable file is renamed and kept,
never deleted.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import layout

HISTORY_MAX = 5000

DEFAULT_SETTINGS: Dict[str, Any] = {
    "layout": layout.DEFAULT,  # see layout.LAYOUTS
    "design": "ascii",      # ascii | classic
    "language": "de",       # de | en | mix
    "error_mode": "block",  # block | free
    "length": "normal",     # short | normal | long
    "difficulty": "normal",  # relaxed | normal | ambitious
    "keyboard": "always",   # always | hesitate | never
    "finger_hint": True,
    "daily_goal": 15,
    "test_seconds": 60,
    "bell": False,
}


def default_path() -> Path:
    env = os.environ.get("ZEHN_DATA")
    if env:
        return Path(env).expanduser()
    base = os.environ.get("XDG_DATA_HOME") or os.path.join("~", ".local", "share")
    return Path(base).expanduser() / "zehn" / "progress.json"


def _fresh() -> Dict[str, Any]:
    return {"version": 1, "settings": dict(DEFAULT_SETTINGS), "lessons": {}, "keys": {},
            "confusions": {}, "history": [], "files": {}}


def _day(ts: float) -> dt.date:
    return dt.datetime.fromtimestamp(ts).date()


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.notice = ""
        self.data = self._load()

    # File -----------------------------------------------------------------
    def _load(self) -> Dict[str, Any]:
        data = _fresh()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError("not a JSON object")
        except FileNotFoundError:
            return data
        except (OSError, ValueError) as exc:
            keep = self.path.with_name(f"{self.path.stem}.unreadable-{int(time.time())}{self.path.suffix}")
            try:
                self.path.rename(keep)
                self.notice = f"Progress file was unreadable; kept it as {keep.name}"
            except OSError:
                self.notice = f"Progress file unreadable ({exc}); not saving over it"
                self.path = keep  # never overwrite a file we could not read
            return data
        for k, v in data.items():
            if not isinstance(raw.get(k), type(v)):
                raw[k] = v
        for k, v in DEFAULT_SETTINGS.items():
            raw["settings"].setdefault(k, v)
        return raw

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=str(self.path.parent), prefix=".progress-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

    # Settings -------------------------------------------------------------
    @property
    def settings(self) -> Dict[str, Any]:
        return self.data["settings"]

    def set_setting(self, key: str, value: Any) -> None:
        self.data["settings"][key] = value
        self.save()

    # Per-layout data --------------------------------------------------------
    @property
    def layout_id(self) -> str:
        lid = self.settings.get("layout", layout.DEFAULT)
        return lid if lid in layout.LAYOUTS else layout.DEFAULT

    def _family_dict(self, name: str) -> Dict[str, Any]:
        """Key statistics are kept per layout family: a QWERTZ 'z' is not a QWERTY 'z'."""
        family = layout.LAYOUTS[self.layout_id].family
        if family == "qwertz":  # the original, un-suffixed tables
            return self.data[name]
        return self.data.setdefault(f"{name}_{family}", {})

    @property
    def keys(self) -> Dict[str, dict]:
        return self._family_dict("keys")

    @property
    def confusions(self) -> Dict[str, int]:
        return self._family_dict("confusions")

    # Recording ------------------------------------------------------------
    def record(self, summary: dict, mode: str, ref: str = "", title: str = "",
               stars: Optional[int] = None, partial: bool = False) -> Dict[str, Any]:
        """Store a finished (or abandoned) session. Returns comparison info."""
        hist: List[dict] = self.data["history"]
        same = [h for h in self.history(mode, complete_only=True, this_layout=True) if h.get("ref") == ref]
        prev_best = max((h["wpm"] for h in same), default=None)
        entry = {"ts": int(time.time()), "mode": mode, "ref": ref, "title": title, "layout": self.layout_id,
                 "secs": summary["secs"], "chars": summary["chars"], "wpm": summary["wpm"],
                 "acc": summary["acc"], "errors": summary["errors"]}
        if stars is not None:
            entry["stars"] = stars
        if partial:
            entry["partial"] = True
        hist.append(entry)
        del hist[:-HISTORY_MAX]
        self._update_keys(summary)

        info: Dict[str, Any] = {"prev_best": prev_best, "attempts": len(same) + 1,
                                "new_best": (not partial and prev_best is not None and summary["wpm"] > prev_best)}
        if mode == "lesson" and ref and not partial:
            rec = self.data["lessons"].setdefault(ref, {"stars": 0, "best_wpm": 0.0, "best_acc": 0.0, "attempts": 0})
            info["stars_before"] = rec["stars"]
            rec["attempts"] += 1
            rec["stars"] = max(rec["stars"], stars or 0)
            rec["best_wpm"] = max(rec["best_wpm"], summary["wpm"])
            rec["best_acc"] = max(rec["best_acc"], summary["acc"])
            rec["last"] = entry["ts"]
        self.save()
        return info

    def _update_keys(self, summary: dict) -> None:
        keys = self.keys
        for ch, (hits, miss, ms, n) in summary.get("per_char", {}).items():
            k = keys.setdefault(ch, {"hits": 0, "miss": 0, "ms": 0, "n": 0})
            k["hits"] += hits
            k["miss"] += miss
            k["ms"] += ms
            k["n"] += n
            if hits >= 3:  # moving averages track your *current* level
                rate = miss / hits
                k["ema_err"] = round(rate if "ema_err" not in k else 0.7 * k["ema_err"] + 0.3 * rate, 4)
            if n >= 3:
                avg = ms / n
                k["ema_ms"] = round(avg if "ema_ms" not in k else 0.7 * k["ema_ms"] + 0.3 * avg, 1)
        conf = self.confusions
        for pair, cnt in summary.get("confusions", {}).items():
            conf[pair] = conf.get(pair, 0) + cnt

    # Queries --------------------------------------------------------------
    def lesson_record(self, key: str) -> Dict[str, Any]:
        return self.data["lessons"].get(key, {})

    def history(self, mode: Optional[str] = None, complete_only: bool = False,
                this_layout: bool = False) -> List[dict]:
        out = self.data["history"]
        if this_layout:
            lid = self.layout_id
            out = [h for h in out if h.get("layout", layout.DEFAULT) == lid]
        if mode:
            out = [h for h in out if h.get("mode") == mode]
        if complete_only:
            out = [h for h in out if not h.get("partial")]
        return out

    def total_secs(self) -> float:
        return sum(h.get("secs", 0) for h in self.data["history"])

    def minutes_on(self, day: dt.date) -> float:
        return sum(h.get("secs", 0) for h in self.data["history"] if _day(h["ts"]) == day) / 60.0

    def minutes_today(self) -> float:
        return self.minutes_on(dt.date.today())

    def daily_minutes(self, days: int = 14) -> List[Tuple[dt.date, float]]:
        today = dt.date.today()
        per: Dict[dt.date, float] = {}
        for h in self.data["history"]:
            d = _day(h["ts"])
            per[d] = per.get(d, 0.0) + h.get("secs", 0) / 60.0
        return [(today - dt.timedelta(days=i), per.get(today - dt.timedelta(days=i), 0.0))
                for i in range(days - 1, -1, -1)]

    def streak(self) -> int:
        """Consecutive days with practice, ending today (or yesterday)."""
        days = {_day(h["ts"]) for h in self.data["history"]}
        d = dt.date.today()
        if d not in days:
            d -= dt.timedelta(days=1)
        n = 0
        while d in days:
            n += 1
            d -= dt.timedelta(days=1)
        return n
