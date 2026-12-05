"""Charts for the index study (reads docs/results/index/; the by-decade panel is descriptive, not pre-registered).

Usage:  python scripts/index_charts.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from techrules.data import load_gspc  # noqa: E402
from techrules.rules import rule_family  # noqa: E402
from techrules.stats import table, with_average  # noqa: E402

OUT = Path("docs/results/index")
LAST = "2026-11-30"


def by_decade() -> pd.DataFrame:
    close = load_gspc("data_store").loc[:LAST]
    dates, p = close.index, close.to_numpy(float)
    rows = []
    for y in range(1930, 2030, 10):
        a = max(int(dates.searchsorted(pd.Timestamp(f"{y}-01-01"))), 200)
        b = int(dates.searchsorted(pd.Timestamp(f"{y + 9}-12-31"), side="right"))
        if b - a < 500:
            continue
        t = with_average(table(p, rule_family(), start=a, end=b)).set_index("rule")
        rows.append({"decade": f"{y}s", **{k: t.at[f"{k} average", "t_buy_sell"] for k in ("VMA", "FMA", "TRB")},
                     "vma_bs_bp": t.at["VMA average", "buy_sell"] * 1e4})
    return pd.DataFrame(rows)


def main() -> int:
    rep = pd.read_csv(OUT / "table_replication.csv").iloc[:42]
    oos = pd.read_csv(OUT / "table_out_of_sample.csv").iloc[:42]
    dec = by_decade()
    dec.to_csv(OUT / "by_decade.csv", index=False)
    fig, axes = plt.subplots(2, 1, figsize=(9, 7.2), gridspec_kw={"height_ratios": [1.2, 1]})
    ax = axes[0]
    x = np.arange(42)
    ax.bar(x - 0.2, rep["t_buy_sell"], 0.4, color="#1f4e79", label="1928–1986 (replication)")
    ax.bar(x + 0.2, oos["t_buy_sell"], 0.4, color="#c0392b", label="1987–2026 (after publication)")
    for v in (1.96, -1.96):
        ax.axhline(v, color="black", lw=0.6, ls="--")
    ax.axhline(0, color="black", lw=0.6)
    for edge in (17.5, 35.5):
        ax.axvline(edge, color="#888888", lw=0.6)
    ax.text(8.5, 0.97, "VMA (18)", transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=8)
    ax.text(26.5, 0.97, "FMA (18)", transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=8)
    ax.text(38.5, 0.97, "TRB (6)", transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=8)
    ax.set_xticks(x, rep["rule"], rotation=90, fontsize=5.5)
    ax.set_ylabel("t-statistic, buy − sell")
    ax.set_title("S&P 500: buy-day minus sell-day returns, 42 rules, before and after 1987")
    ax.legend(frameon=False, fontsize=8, loc="upper right", bbox_to_anchor=(1.0, 0.9))
    ax = axes[1]
    xd = np.arange(len(dec))
    for i, (k, c) in enumerate((("VMA", "#1f4e79"), ("FMA", "#7f8c8d"), ("TRB", "#d4a017"))):
        ax.bar(xd + (i - 1) * 0.27, dec[k], 0.27, color=c, label=f"{k} average")
    ax.axhline(1.96, color="black", lw=0.6, ls="--")
    ax.axhline(0, color="black", lw=0.6)
    ax.set_xticks(xd, dec["decade"])
    ax.set_ylabel("average t, buy − sell")
    ax.set_title("By decade (descriptive, not pre-registered)", fontsize=10)
    ax.legend(frameon=False, fontsize=8, ncol=3)
    fig.tight_layout()
    fig.savefig(OUT / "t_stats.png", dpi=130)
    print(dec.round(2).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
