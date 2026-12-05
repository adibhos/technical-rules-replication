"""S&P 500 index levels (^GSPC, Yahoo, from 1927-12-30) through quantcore's close-only index path.

quantcore's rule I04 flags daily moves beyond 8% that reverse by at least 70% the next day. On ^GSPC it
flags nine days (checked 2026-12-04). Each was judged against the volatility of its own period (robust
z-score against the trailing 63-day median absolute move):

* accepted as genuine (very volatile periods, |z| <= 7.5): listed in :data:`ACCEPTED`;
* treated as suspected bad ticks (8.2 and 7.1 sigma in a calm, rising 1935 market, each fully reversed the
  next day): listed in :data:`SUSPECT`. The primary series replaces each with the geometric mean of its
  neighbours; the unrepaired series is run as a robustness check.

No second data source was used to verify any of these days.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from quantcore.data.index_series import IndexRules, download_index, load_index, save_index

SYMBOL = "^GSPC"
ACCEPTED = {
    "1929-10-29": "October 1929 crash (z = -7.5)",
    "1931-10-05": "1931 (z = -4.7)",
    "1932-08-12": "1932 (z = -2.1)",
    "1932-10-10": "1932 (z = -2.1)",
    "1933-07-21": "July 1933 (z = -4.1)",
    "2020-03-12": "March 2020 (Covid)",
    "2020-03-13": "March 2020 (Covid)",
}
SUSPECT = {
    "1935-04-16": "-10.5% (z = -8.2) reversed next day in a calm market",
    "1935-08-16": "-8.3% (z = -7.1) reversed next day in a calm market",
}


def rules() -> IndexRules:
    return IndexRules(known_moves={**ACCEPTED, **SUSPECT})


def download(store_root: str | Path, start: str = "1927-01-01") -> Path:
    """Fetch ^GSPC from Yahoo into ``<store_root>/index/`` (network; data stays out of git)."""
    return save_index(store_root, SYMBOL, download_index(SYMBOL, start))


def repair(close: pd.Series, dates=tuple(SUSPECT)) -> pd.Series:
    """Replace each listed close with the geometric mean of the closes either side of it."""
    out = close.copy()
    for d in dates:
        i = out.index.get_loc(pd.Timestamp(d))
        out.iloc[i] = float(np.sqrt(close.iloc[i - 1] * close.iloc[i + 1]))
    return out


def load_gspc(store_root: str | Path, repaired: bool = True, end: str | None = None) -> pd.Series:
    close = load_index(store_root, SYMBOL, rules(), end=end)
    return repair(close) if repaired else close
