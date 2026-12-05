"""Data-snooping-robust tests across the rule family: White's Reality Check and Hansen's SPA.

Following Sullivan, Timmermann and White (1999), eq. (2): for rule k on day t,

    f_k,t = ln(1 + y_{t+1} S_k,t) - ln(1 + y_{t+1} S_0,t)

with y the simple return of the index, S in {1, 0, -1} the rule's position and the benchmark S_0 = 0
(always out of the market) for the mean-return criterion. The null is that no rule beats the
benchmark: max_k E[f_k] <= 0.

* **Reality Check** (White 2000): V = max_k sqrt(n) mean(f_k); bootstrap V*_b = max_k sqrt(n) (mean(f*_k)
  - mean(f_k)) on Politis-Romano stationary-bootstrap resamples of the days (same index for every rule,
  so the dependence between rules is kept). p = share of V*_b > V.
* **SPA** (Hansen 2005, consistent version): studentised by each rule's bootstrap standard deviation,
  and rules that are clearly bad do not inflate the p-value.
* **Nominal p-value**: the same bootstrap applied to the best rule alone (ignores the search).

Sharpe-ratio criterion (STW Table V): each rule earns y when long, -y when short and the risk-free rate
when neutral; the statistic is its daily Sharpe ratio of returns in excess of the risk-free rate, against
a benchmark of 0, bootstrapped the same way.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from quantcore.analysis.montecarlo import stationary_bootstrap_indices


@dataclass(frozen=True)
class SnoopingResult:
    best: int                     # column of the best rule
    stat: float                   # its performance (mean of f, or Sharpe)
    rc_p: float                   # White's Reality Check p-value
    spa_p: float                  # Hansen's SPA (consistent) p-value
    nominal_p: float              # bootstrap p-value of the best rule alone
    n: int
    n_rules: int
    n_boot: int


def performance_matrix(y: np.ndarray, positions: np.ndarray) -> np.ndarray:
    """f[t, k] = ln(1 + y[t] S[t, k]) for the mean criterion (y[t] is the return earned on row t)."""
    return np.log1p(y[:, None] * positions)


def _boot_indices(n: int, n_boot: int, mean_block: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return np.stack([stationary_bootstrap_indices(n, mean_block, rng) for _ in range(n_boot)])


def snooping_test(f: np.ndarray, n_boot: int = 500, mean_block: float = 10.0, seed: int = 0) -> SnoopingResult:
    """Reality Check, SPA and nominal p for the mean criterion; ``f`` is (days, rules)."""
    f = np.asarray(f, dtype=float)
    n, k = f.shape
    fbar = f.mean(axis=0)
    idx = _boot_indices(n, n_boot, mean_block, seed)
    boot = np.stack([f[i].mean(axis=0) for i in idx])           # (B, k)
    return _pvalues(fbar, boot, n, n_boot)


def sharpe_test(excess_by_rule: np.ndarray, n_boot: int = 500, mean_block: float = 10.0,
                seed: int = 0) -> SnoopingResult:
    """The same tests with each rule's daily Sharpe ratio of excess returns as the statistic (benchmark 0)."""
    x = np.asarray(excess_by_rule, dtype=float)
    n, k = x.shape

    def sharpe(a: np.ndarray) -> np.ndarray:
        sd = a.std(axis=0, ddof=1)
        return np.where(sd > 0, a.mean(axis=0) / np.where(sd > 0, sd, 1.0), 0.0)

    s = sharpe(x)
    idx = _boot_indices(n, n_boot, mean_block, seed)
    boot = np.stack([sharpe(x[i]) for i in idx])
    return _pvalues(s, boot, n, n_boot)


def _pvalues(stat: np.ndarray, boot: np.ndarray, n: int, n_boot: int) -> SnoopingResult:
    root = np.sqrt(n)
    centred = root * (boot - stat)                                # (B, k)
    best = int(np.argmax(stat))
    v = root * stat.max()
    rc_p = float((centred.max(axis=1) > v).mean())
    nominal_p = float((centred[:, best] > root * stat[best]).mean())
    omega = centred.std(axis=0, ddof=1)
    omega = np.where(omega > 0, omega, np.inf)
    t_spa = max(0.0, float((root * stat / omega).max()))
    # Hansen's consistent recentring: a rule that is clearly worse than the benchmark keeps its own
    # (negative) mean in the bootstrap; every other rule is centred at the null boundary, 0.
    clearly_bad = root * stat / omega < -np.sqrt(2 * np.log(np.log(n)))
    mu_c = np.where(clearly_bad, stat, 0.0)
    z = root * (boot - stat + mu_c) / omega
    t_boot = np.maximum(z.max(axis=1), 0.0)
    spa_p = float((t_boot > t_spa).mean())
    return SnoopingResult(best, float(stat[best]), rc_p, spa_p, nominal_p, n, len(stat), n_boot)
