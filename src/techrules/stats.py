"""Buy-day / sell-day return statistics per rule, in the layout of BLL's tables.

For a VMA rule every classified day contributes its next-day log return. For FMA / TRB rules every
kept signal contributes the cumulative log return over the following ``hold`` days.

t-statistics (docs/preregistration.md; to be checked against BLL's own definition once the paper is read):

    t_buy  = (mean_buy  - mean_all) / sqrt(var_all / N_buy  + var_all / N_all)
    t_sell = (mean_sell - mean_all) / sqrt(var_all / N_sell + var_all / N_all)
    t_bs   = (mean_buy  - mean_sell) / sqrt(var_all / N_buy + var_all / N_sell)

where mean_all / var_all are the unconditional mean and variance of the same return horizon (daily for
VMA, ``hold``-day for FMA / TRB) over the sample, and N_all its number of observations.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .rules import HOLD_DAYS, Rule, event_signals, forward_sum, vma_state

COLUMNS = ["rule", "kind", "n_buy", "n_sell", "mean_buy", "mean_sell", "buy_gt0", "sell_gt0", "buy_sell",
           "t_buy", "t_sell", "t_buy_sell", "mean_all", "sd_all", "n_all", "sd_buy", "sd_sell"]


def log_returns_next(price: np.ndarray) -> np.ndarray:
    """r_next[t] = log(p[t+1] / p[t]); NaN on the last day."""
    lp = np.log(np.asarray(price, dtype=float))
    return np.append(np.diff(lp), np.nan)


def _t(a: float, b: float, var: float, na: int, nb: int) -> float:
    if na == 0 or nb == 0 or not var > 0:
        return np.nan
    return float((a - b) / np.sqrt(var / na + var / nb))


def rule_stats(price: np.ndarray, rule: Rule, hold: int = HOLD_DAYS, start: int = 0,
               end: int | None = None) -> dict:
    """Statistics for one rule over signal days t in [start, end) (positions in ``price``).

    The rule is computed on the whole ``price`` array, so a sample that starts at ``start`` uses the
    history before it to form its first moving averages (as a trader would).
    """
    end = len(price) if end is None else end
    r1 = log_returns_next(price)
    if rule.kind == "VMA":
        horizon = r1
        state = vma_state(price, rule)
    else:
        horizon = forward_sum(r1, hold)
        state = event_signals(price, rule, hold)
    sl = slice(start, end)
    h, s = horizon[sl], state[sl]
    ok = np.isfinite(h)
    allr = h[ok]
    buy, sell = h[ok & (s == 1)], h[ok & (s == -1)]
    m, v, n = float(allr.mean()), float(allr.var(ddof=1)), len(allr)
    mb = float(buy.mean()) if len(buy) else np.nan
    ms = float(sell.mean()) if len(sell) else np.nan
    return {"rule": rule.name, "kind": rule.kind, "n_buy": len(buy), "n_sell": len(sell), "mean_buy": mb,
            "mean_sell": ms, "buy_gt0": float((buy > 0).mean()) if len(buy) else np.nan,
            "sell_gt0": float((sell > 0).mean()) if len(sell) else np.nan, "buy_sell": mb - ms,
            "t_buy": _t(mb, m, v, len(buy), n), "t_sell": _t(ms, m, v, len(sell), n),
            "t_buy_sell": _t(mb, ms, v, len(buy), len(sell)), "mean_all": m, "sd_all": float(np.sqrt(v)),
            "n_all": n, "sd_buy": float(buy.std(ddof=1)) if len(buy) > 1 else np.nan,
            "sd_sell": float(sell.std(ddof=1)) if len(sell) > 1 else np.nan}


def table(price: np.ndarray, rules: list[Rule], hold: int = HOLD_DAYS, start: int = 0,
          end: int | None = None) -> pd.DataFrame:
    rows = [rule_stats(price, r, hold, start, end) for r in rules]
    return pd.DataFrame(rows, columns=COLUMNS)


def with_average(tab: pd.DataFrame) -> pd.DataFrame:
    """Append BLL-style 'Average' rows per rule kind (simple means of the rule rows)."""
    out = [tab]
    for kind, g in tab.groupby("kind", sort=False):
        avg = g.drop(columns=["rule", "kind"]).mean(numeric_only=True)
        out.append(pd.DataFrame([{"rule": f"{kind} average", "kind": kind, **avg.to_dict()}]))
    return pd.concat(out, ignore_index=True)
