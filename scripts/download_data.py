"""Fetch the study's data into the git-ignored ``data_store/`` (network).

* ^GSPC daily closes from Yahoo, through quantcore's index path (validated on load, see techrules.data)
* SPY daily bars through the quantcore stock / ETF pipeline:  ``techrules run`` (same as any quantcore repo)
* FRED DTB3 (3-month T-bill) to ``data_store/rates/DTB3.csv``

Usage:  python scripts/download_data.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from techrules.data import download, load_gspc

DTB3_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DTB3"


def main() -> int:
    root = Path("data_store")
    print("saved", download(root))
    s = load_gspc(root)
    print(f"^GSPC {s.index[0].date()} .. {s.index[-1].date()}: {len(s)} closes, validated")
    rates = root / "rates" / "DTB3.csv"
    if not rates.exists():
        rates.parent.mkdir(parents=True, exist_ok=True)
        pd.read_csv(DTB3_URL).to_csv(rates, index=False)
        print("saved", rates)
    return 0


if __name__ == "__main__":
    sys.exit(main())
