"""Chart for study part 5 (reads docs/results/traded_1997/ and docs/results/traded/).

Usage:  python scripts/traded_charts.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

RUN = Path("docs/results/traded_1997")


def main() -> int:
    rule = pd.read_csv(RUN / "daily_rule.csv", index_col=0, parse_dates=True)
    hold = pd.read_csv(RUN / "daily_hold.csv", index_col=0, parse_dates=True)
    null = pd.read_csv(RUN / "null_runs.csv")
    s = json.loads((RUN / "summary.json").read_text())
    fig, axes = plt.subplots(2, 1, figsize=(9, 6.6), gridspec_kw={"height_ratios": [1.6, 1]})
    ax = axes[0]
    ax.plot(rule.index, rule["equity"] / rule["equity"].iloc[0], color="#1f4e79", lw=1.3,
            label="200-day rule, long / cash (limit orders, T-bill cash)")
    ax.plot(hold.index, hold["equity"] / hold["equity"].iloc[0], color="#999999", lw=1.0,
            label="Buy and hold SPY (same engine)")
    out = rule["gross"] < 0.5 * rule["equity"]
    ax.fill_between(rule.index, 0, 1, where=out, transform=ax.get_xaxis_transform(), color="#c0392b", alpha=0.12,
                    lw=0, label="Rule in cash")
    ax.set_yscale("log")
    ax.set_ylabel("Growth of $1 (log)")
    ax.set_title("SPY 1997–2026, after IBKR costs")
    ax.legend(loc="upper left", frameon=False, fontsize=8)
    ax = axes[1]
    ax.hist(null["xs_sharpe"], bins=25, color="#bbbbbb", label="Random timing, same exposure (100 runs)")
    ax.axvline(s["rule_xs_sharpe"], color="#1f4e79", lw=2, label=f"200-day rule {s['rule_xs_sharpe']:.2f}")
    ax.axvline(s["hold_xs_sharpe"], color="#555555", lw=1.5, ls=":", label=f"Buy and hold {s['hold_xs_sharpe']:.2f}")
    ax.set_xlabel("Sharpe ratio (excess over T-bills)")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(RUN / "spy_rule.png", dpi=130)
    return 0


if __name__ == "__main__":
    sys.exit(main())
