"""Study part 5 (docs/preregistration.md): the 200-day rule traded long / cash on SPY through quantcore.

Runs: the rule and buy and hold with limit fills and T-bill cash (primary), with next-open market orders,
with 0% cash; all 18 VMA rules; 100 random-timing nulls. Writes docs/results/traded/.
Usage:  python scripts/traded_study.py [--null-runs 100] [--jobs 4]
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from dataclasses import replace
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
from quantcore.analysis.montecarlo import permutation_pvalue, stationary_bootstrap_indices
from quantcore.engine.study import Job, default_jobs, run_jobs

from techrules.rules import rule_family
from techrules.strategy import BuyAndHold, RandomTimingStrategy, RuleStrategy, load_config

OUT = Path("docs/results/traded")
LAST = "2026-11-30"
SUBPERIODS = {"1994_2007": ("1994-01-01", "2007-12-31"), "2008_2019": ("2008-01-01", "2019-12-31"),
              "2020_end": ("2020-01-01", LAST)}


def daily_rf(dates: pd.DatetimeIndex) -> pd.Series:
    """T-bill return from close t-1 to close t: DTB3 at t-1 (annual %, ffilled) x calendar days / 360."""
    rates = pd.read_csv("data_store/rates/DTB3.csv")
    rates.columns = ["date", "rate"]
    s = pd.Series(pd.to_numeric(rates["rate"], errors="coerce").to_numpy(), index=pd.to_datetime(rates["date"]))
    s = s.dropna()
    s = s.reindex(s.index.union(dates)).ffill().loc[dates]
    days = pd.Series(dates, index=dates).diff().dt.days
    return (s.shift(1) / 100.0 * days / 360.0).fillna(0.0)


def excess_returns(equity: pd.Series) -> pd.Series:
    r = equity.pct_change().dropna()
    return r - daily_rf(r.index)


def sharpe(x: pd.Series) -> float:
    sd = x.std(ddof=1)
    return float(x.mean() / sd * np.sqrt(252)) if sd > 0 else float("nan")


def extra(r, _extras) -> dict:
    d = r.daily
    ex = excess_returns(d["equity"])
    out = {"xs_sharpe": sharpe(ex), "time_in_market": float((d["gross"] > 0.5 * d["equity"]).mean()),
           "n_fills": int(len(r.fills))}
    for k, (a, b) in SUBPERIODS.items():
        out[f"xs_sharpe_{k}"] = sharpe(ex.loc[a:b])
    return out


def diff_interval(a: pd.Series, b: pd.Series, n_boot=1000, block=10.0, seed=5) -> dict:
    """90% stationary-bootstrap interval of Sharpe(a) - Sharpe(b) on paired daily excess returns."""
    x = pd.concat([a, b], axis=1).dropna().to_numpy()
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(n_boot):
        s = x[stationary_bootstrap_indices(len(x), block, rng)]
        sd = s.std(axis=0, ddof=1)
        diffs.append((s.mean(axis=0) / sd * np.sqrt(252)) @ np.array([1.0, -1.0]))
    d = np.array(diffs)
    return {"p05": float(np.percentile(d, 5)), "median": float(np.median(d)), "p95": float(np.percentile(d, 95)),
            "actual": sharpe(pd.Series(x[:, 0])) - sharpe(pd.Series(x[:, 1]))}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config/pipeline.yaml")
    ap.add_argument("--jobs", type=int, default=default_jobs())
    ap.add_argument("--null-runs", type=int, default=100)
    ap.add_argument("--start", default=None, help="smoke tests only: a later backtest start")
    ap.add_argument("--out", default="docs/results/traded")
    args = ap.parse_args()
    logging.basicConfig(level=logging.WARNING, stream=sys.stdout)
    global OUT
    OUT = Path(args.out)
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    base = load_config(args.config)
    base = replace(base, backtest=replace(base.backtest, end=LAST, start=args.start or base.backtest.start))
    market = replace(base, backtest=replace(base.backtest, fill="next_open"))
    cash0 = replace(base, backtest=replace(base.backtest, cash_rate_file=None))

    def job(name, cfg, factory, keep=False, seed=0, **tags):
        return Job(name, cfg, factory, seed=seed, keep_daily=keep, extra_metrics=extra, tags=tags)

    runs = [job("rule", base, RuleStrategy, keep=True, variant="primary"),
            job("hold", base, BuyAndHold, keep=True, variant="primary"),
            job("rule_market", market, RuleStrategy, keep=True, variant="market"),
            job("hold_market", market, BuyAndHold, keep=True, variant="market"),
            job("rule_cash0", cash0, RuleStrategy, variant="cash0"),
            job("hold_cash0", cash0, BuyAndHold, variant="cash0")]
    for r in rule_family():
        if r.kind == "VMA":
            cfg = replace(base, trade=replace(base.trade, short=r.short, long=r.long, band=r.band))
            runs.append(job(f"vma_{r.name}", cfg, RuleStrategy, variant="vma18", rule=r.name))
    rows = run_jobs(runs, args.jobs)
    res = {r["name"]: r for r in rows}
    print(f"main runs done {time.time() - t0:.0f}s", flush=True)
    nulls = [job(f"null_{s}", base, partial(RandomTimingStrategy, seed=s), seed=s, variant="null")
             for s in range(1, args.null_runs + 1)]
    null = pd.DataFrame(run_jobs(nulls, args.jobs))
    print(f"nulls done {time.time() - t0:.0f}s", flush=True)

    strip = [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows]
    pd.DataFrame(strip).to_csv(OUT / "runs.csv", index=False)
    null.to_csv(OUT / "null_runs.csv", index=False)
    for n in ("rule", "hold", "rule_market", "hold_market"):
        res[n]["_daily"][["equity", "gross"]].to_csv(OUT / f"daily_{n}.csv")

    rule, hold = res["rule"], res["hold"]
    ex_rule, ex_hold = excess_returns(rule["_daily"]["equity"]), excess_returns(hold["_daily"]["equity"])
    interval = diff_interval(ex_rule, ex_hold)
    p_null = permutation_pvalue(rule["xs_sharpe"], null["xs_sharpe"])
    criteria = {"sharpe_diff_p05_above_zero": bool(interval["p05"] > 0),
                "random_timing_p_below_0.05": bool(p_null < 0.05),
                "market_orders_sharpe_above_hold":
                    bool(res["rule_market"]["xs_sharpe"] > res["hold_market"]["xs_sharpe"])}
    vma = pd.DataFrame([r for r in strip if r.get("variant") == "vma18"])
    out = {"start": str(rule["_daily"].index[0].date()), "end": str(rule["_daily"].index[-1].date()),
           "rule_xs_sharpe": rule["xs_sharpe"], "hold_xs_sharpe": hold["xs_sharpe"],
           "sharpe_difference_interval": interval, "null_runs": len(null), "null_p": p_null,
           "null_median_xs_sharpe": float(null["xs_sharpe"].median()),
           "null_p95_xs_sharpe": float(null["xs_sharpe"].quantile(0.95)),
           "vma18_beating_hold": int((vma["xs_sharpe"] > hold["xs_sharpe"]).sum()),
           "success_criteria": criteria, "works": all(criteria.values()),
           "runtime_seconds": round(time.time() - t0)}
    (OUT / "summary.json").write_text(json.dumps(out, indent=2, default=float), encoding="utf-8")
    cols = ["name", "xs_sharpe", "full_sharpe", "full_cagr", "full_ann_volatility", "full_max_drawdown",
            "time_in_market", "n_fills", "full_total_costs"]
    cols = [c for c in cols if c in strip[0]]
    print(pd.DataFrame(strip)[cols].round(3).to_string())
    print(json.dumps(out, indent=1, default=float))
    return 0


if __name__ == "__main__":
    np.seterr(all="ignore")
    sys.exit(main())
