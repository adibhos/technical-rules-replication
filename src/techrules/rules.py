"""The trading-rule family: moving-average and trading-range-break rules on a daily index level.

Notation follows Brock, Lakonishok and LeBaron (1992) as described by Sullivan, Timmermann and White
(1999, Appendix A.2): a rule (s, l, b) compares a short moving average of s days (s = 1 is the price
itself) with a long one of l days, with a band b. Definitions used here (docs/preregistration.md):

* **VMA (variable-length MA)** — every day is classified at its close t: buy if
  short_t > long_t * (1 + b), sell if short_t < long_t * (1 - b), neither inside the band. The return
  credited to the day is the next day's log return r_{t+1}.
* **FMA (fixed-length MA)** — a signal is a crossing: buy on the first close where
  short > long * (1 + b) after a close where it was not; sell symmetrically. The return credited to a
  signal is the cumulative log return over the next ``hold`` days; signals during a holding period are
  ignored.
* **TRB (trading-range break)** — buy signal when the close exceeds the maximum of the previous l
  closes by more than b; sell signal when it falls below the minimum of the previous l closes by more
  than b. Credited like FMA: the next ``hold`` days' cumulative return, overlapping signals ignored.

Every quantity at t uses closes up to t only; tests check that changing later prices never changes
a decision at or before t.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

HOLD_DAYS = 10
SHORTS = (1, 2, 5)
LONGS = (50, 150, 200)
BANDS = (0.0, 0.01)
TRB_LENGTHS = (50, 150, 200)


@dataclass(frozen=True)
class Rule:
    kind: str            # "VMA" | "FMA" | "TRB"
    short: int           # 1 for TRB
    long: int
    band: float

    @property
    def name(self) -> str:
        return f"{self.kind}({self.short},{self.long},{self.band:g})"


def rule_family() -> list[Rule]:
    """The pre-registered family: 18 VMA + 18 FMA + 6 TRB = 42 rules (superset of BLL's 26)."""
    ma = [(s, lg, b) for s in SHORTS for lg in LONGS for b in BANDS]
    return ([Rule("VMA", s, lg, b) for s, lg, b in ma] + [Rule("FMA", s, lg, b) for s, lg, b in ma]
            + [Rule("TRB", 1, n, b) for n in TRB_LENGTHS for b in BANDS])


def moving_average(price: np.ndarray, n: int) -> np.ndarray:
    """Trailing mean of the last n closes including t; NaN for the first n-1 days."""
    p = np.asarray(price, dtype=float)
    out = np.full(len(p), np.nan)
    if n <= 1:
        return p.copy()
    c = np.cumsum(np.insert(p, 0, 0.0))
    out[n - 1:] = (c[n:] - c[:-n]) / n
    return out


def _rolling_extreme(price: np.ndarray, n: int, fn) -> np.ndarray:
    """max / min of the previous n closes (t-n .. t-1), NaN until n exist."""
    p = np.asarray(price, dtype=float)
    out = np.full(len(p), np.nan)
    if len(p) <= n:
        return out
    win = np.lib.stride_tricks.sliding_window_view(p[:-1], n)          # windows ending at t-1
    out[n:] = fn(win, axis=1)
    return out


def vma_state(price: np.ndarray, rule: Rule) -> np.ndarray:
    """+1 buy day, -1 sell day, 0 inside the band or not yet defined."""
    s, lg = moving_average(price, rule.short), moving_average(price, rule.long)
    state = np.zeros(len(price), dtype=np.int8)
    ok = np.isfinite(lg) & np.isfinite(s)
    state[ok & (s > lg * (1 + rule.band))] = 1
    state[ok & (s < lg * (1 - rule.band))] = -1
    return state


def raw_signals(price: np.ndarray, rule: Rule) -> np.ndarray:
    """FMA crossings / TRB breaks before the holding-period filter: +1, -1 or 0 per day."""
    p = np.asarray(price, dtype=float)
    sig = np.zeros(len(p), dtype=np.int8)
    if rule.kind == "FMA":
        st = vma_state(p, rule)
        above, below = st == 1, st == -1
        defined = np.isfinite(moving_average(p, rule.long))
        prev_def = np.r_[False, defined[:-1]]
        sig[1:][(above[1:] & ~above[:-1]) & prev_def[1:]] = 1
        sig[1:][(below[1:] & ~below[:-1]) & prev_def[1:]] = -1
    elif rule.kind == "TRB":
        hi = _rolling_extreme(p, rule.long, np.max)
        lo = _rolling_extreme(p, rule.long, np.min)
        ok = np.isfinite(hi)
        sig[ok & (p > hi * (1 + rule.band))] = 1
        sig[ok & (p < lo * (1 - rule.band))] = -1
    else:
        raise ValueError(f"raw_signals is for FMA / TRB rules, not {rule.kind}")
    return sig


def held_signals(sig: np.ndarray, hold: int = HOLD_DAYS) -> np.ndarray:
    """Keep a signal only if no earlier kept signal is still holding (signals inside a hold are ignored)."""
    kept = np.zeros_like(sig)
    busy_until = -1
    for t in np.flatnonzero(sig):
        if t > busy_until:
            kept[t] = sig[t]
            busy_until = t + hold
    return kept


def event_signals(price: np.ndarray, rule: Rule, hold: int = HOLD_DAYS) -> np.ndarray:
    """FMA / TRB signals after the holding-period filter."""
    return held_signals(raw_signals(price, rule), hold)


def positions(price: np.ndarray, rule: Rule, hold: int = HOLD_DAYS) -> np.ndarray:
    """Market position held from close t to close t+1: +1 long, -1 short, 0 out.

    VMA: the day's state. FMA / TRB: the signal's side for the ``hold`` days after it.
    Used for the Reality Check (STW's S_k) and the traded strategy.
    """
    if rule.kind == "VMA":
        return vma_state(price, rule).astype(float)
    sig = event_signals(price, rule, hold)
    pos = np.zeros(len(sig))
    for t in np.flatnonzero(sig):
        pos[t:t + hold] = sig[t]
    return pos


def forward_sum(r_next: np.ndarray, hold: int) -> np.ndarray:
    """Sum of r_next[t .. t+hold-1] for each t (NaN if it runs past the end). r_next[t] = r_{t+1}."""
    c = np.cumsum(np.insert(np.nan_to_num(r_next), 0, 0.0))
    out = np.full(len(r_next), np.nan)
    if len(r_next) >= hold:
        out[: len(r_next) - hold + 1] = c[hold:] - c[: len(r_next) - hold + 1]
    return out
