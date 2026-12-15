"""Turn raw key statistics into weak keys, heatmaps and session feedback."""
from __future__ import annotations

import statistics
from typing import Dict, Iterable, List, Optional, Tuple

from . import layout

LOWER = frozenset("abcdefghijklmnopqrstuvwxyzäöüß")
MIN_HITS = 8
ERR_LEVELS = (0.02, 0.04, 0.07, 0.12)     # error rate thresholds for heat levels 1-4
SPEED_LEVELS = (0.85, 1.0, 1.2, 1.5)      # latency / median thresholds


def err_rate(st: dict) -> float:
    if "ema_err" in st:
        return st["ema_err"]
    return st["miss"] / st["hits"] if st.get("hits") else 0.0


def latency(st: dict) -> Optional[float]:
    if "ema_ms" in st:
        return st["ema_ms"]
    return st["ms"] / st["n"] if st.get("n") else None


def median_ms(keys: Dict[str, dict]) -> float:
    vals = [latency(st) for st in keys.values() if st.get("hits", 0) >= MIN_HITS and latency(st)]
    return statistics.median(vals) if vals else 300.0


def weak_keys(keys: Dict[str, dict], candidates: Iterable[str], n: int = 3) -> List[str]:
    """The keys most worth practising: many mistakes, or slow compared to the rest."""
    med = median_ms(keys)
    scored: List[Tuple[float, str]] = []
    for ch in candidates:
        if ch == " ":
            continue
        st = keys.get(ch)
        if not st or st.get("hits", 0) < MIN_HITS:
            if ch in LOWER:
                scored.append((0.45, ch))  # not enough data yet: worth a look
            continue
        ms = latency(st) or med
        scored.append((err_rate(st) * 10 + max(0.0, ms / med - 1.0) * 1.5, ch))
    scored.sort(key=lambda t: (-t[0], t[1]))
    return [ch for _, ch in scored[:n]]


def per_key(keys: Dict[str, dict]) -> Dict[str, dict]:
    """Aggregate character stats onto physical keys (a, A and @ share one key)."""
    agg: Dict[str, dict] = {}
    for ch, st in keys.items():
        stroke = layout.stroke(ch)
        if stroke is None or ch == " ":
            continue
        a = agg.setdefault(stroke.key.id, {"hits": 0, "miss": 0, "w_err": 0.0, "w_ms": 0.0, "n_ms": 0})
        hits = st.get("hits", 0)
        a["hits"] += hits
        a["miss"] += st.get("miss", 0)
        a["w_err"] += err_rate(st) * hits
        ms = latency(st)
        if ms:
            a["w_ms"] += ms * hits
            a["n_ms"] += hits
    for a in agg.values():
        a["err"] = a["w_err"] / a["hits"] if a["hits"] else 0.0
        a["ms"] = a["w_ms"] / a["n_ms"] if a["n_ms"] else None
    return agg


def heat_levels(keys: Dict[str, dict], metric: str) -> Dict[str, int]:
    """Key id -> 0 (great) .. 4 (needs work); keys without enough data are left out."""
    agg = per_key(keys)
    out: Dict[str, int] = {}
    if metric == "errors":
        for kid, a in agg.items():
            if a["hits"] >= MIN_HITS:
                out[kid] = sum(a["err"] >= t for t in ERR_LEVELS)
    else:
        vals = [a["ms"] for a in agg.values() if a["hits"] >= MIN_HITS and a["ms"]]
        if not vals:
            return out
        med = statistics.median(vals)
        for kid, a in agg.items():
            if a["hits"] >= MIN_HITS and a["ms"]:
                out[kid] = sum(a["ms"] / med >= t for t in SPEED_LEVELS)
    return out


def ranked(keys: Dict[str, dict], metric: str, n: int = 8) -> List[Tuple[str, float, Optional[float], int]]:
    """[(char, error rate, ms, hits)] worst first."""
    rows = [(ch, err_rate(st), latency(st), st.get("hits", 0))
            for ch, st in keys.items() if ch != " " and st.get("hits", 0) >= MIN_HITS]
    if metric == "errors":
        rows.sort(key=lambda r: -r[1])
    else:
        rows = [r for r in rows if r[2]]
        rows.sort(key=lambda r: -(r[2] or 0))
    return rows[:n]


def top_confusions(conf: Dict[str, int], n: int = 5) -> List[Tuple[str, str, int]]:
    rows = [(k[0], k[1:], v) for k, v in conf.items() if len(k) >= 2]
    rows.sort(key=lambda r: -r[2])
    return rows[:n]


def session_trouble(summary: dict, n: int = 4):
    """(most missed [(ch, misses)], slowest [(ch, ms)]) for one session."""
    per = summary.get("per_char", {})
    missed = sorted(((ch, v[1]) for ch, v in per.items() if v[1] > 0 and ch != " "),
                    key=lambda t: -t[1])[:n]
    slow = sorted(((ch, v[2] / v[3]) for ch, v in per.items() if v[3] >= 3 and ch != " "),
                  key=lambda t: -t[1])[:n]
    return missed, slow


def char_name(ch: str) -> str:
    return {" ": "space"}.get(ch, ch)
