"""Study parts 1-4a on ^GSPC (docs/preregistration.md): BLL tables, bootstrap nulls, Reality Check / SPA.

Writes to docs/results/index/: tables per period (CSV), bootstrap shares, snooping p-values, summary.json.
Usage:  python scripts/index_study.py [--n-boot 500] [--sims 500]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from techrules.data import load_gspc
from techrules.nulls import fit_ar1, fit_garch_m, simulate_paths
from techrules.reality_check import performance_matrix, sharpe_test, snooping_test
from techrules.rules import positions, rule_family
from techrules.stats import table, with_average

OUT = Path("docs/results/index")
STORE = Path("data_store")
LAST = "2026-11-30"                       # last full month of data at the time of the run
FIRST_SIGNAL = 200                        # every rule needs 200 closes of history
PERIODS = {                               # name: (start, end, role)
    "replication": ("1928-01-01", "1986-12-31", "primary"),
    "rep_1928_1938": ("1928-01-01", "1938-12-31", "subperiod"),
    "rep_1939_1962": ("1939-01-01", "1962-06-30", "subperiod"),
    "rep_1962_1986": ("1962-07-01", "1986-12-31", "subperiod"),
    "out_of_sample": ("1987-01-01", LAST, "primary"),
    "oos_1987_1996": ("1987-01-01", "1996-12-31", "subperiod"),
    "oos_1997_end": ("1997-01-01", LAST, "subperiod"),
}
SHARPE_PERIODS = {"sharpe_1954_1986": ("1954-01-01", "1986-12-31"), "sharpe_out_of_sample": ("1987-01-01", LAST)}
NULL_PERIODS = ("replication", "out_of_sample")
MODELS = ("random_walk", "ar1", "garch_m")
COMPARE = ("mean_buy", "mean_sell", "buy_sell", "sd_buy", "sd_sell")


def bounds(dates: pd.DatetimeIndex, start: str, end: str) -> tuple[int, int]:
    a = max(int(dates.searchsorted(pd.Timestamp(start))), FIRST_SIGNAL)
    b = int(dates.searchsorted(pd.Timestamp(end), side="right"))
    return a, b


def bll_table(p: np.ndarray, a: int, b: int) -> pd.DataFrame:
    return with_average(table(p, rule_family(), start=a, end=b))


def _sim_tables(args) -> list[pd.DataFrame]:
    head, r, model, seeds, fitted, a, b = args
    out = []
    for s in seeds:
        sim = simulate_paths(r, model, 1, seed=s, fitted=fitted)[0]
        p = np.concatenate([head, head[-1] * np.exp(np.cumsum(sim))])
        t = bll_table(p, a, b)
        out.append(t.set_index("rule")[list(COMPARE)])
    return out


def bootstrap_shares(p: np.ndarray, a: int, b: int, real: pd.DataFrame, n_sims: int, jobs: int):
    """Share of simulated series with each statistic above the real one, per rule and model."""
    r = np.diff(np.log(p[a:b + 1]))                   # the period's own returns (incl. the last day's next)
    r = r[np.isfinite(r)]
    head = p[: a + 1]
    b_sim = a + len(r)
    fits = {"random_walk": None, "ar1": fit_ar1(r), "garch_m": fit_garch_m(r)}
    params = {"ar1": {"a": fits["ar1"].a, "rho": fits["ar1"].rho},
              "garch_m": {k: getattr(fits["garch_m"], k) for k in ("mu", "lam", "omega", "alpha", "beta", "loglik")}}
    real_i = real.set_index("rule")[list(COMPARE)]
    shares = {}
    for model in MODELS:
        seeds = np.arange(n_sims) + 1000 * (MODELS.index(model) + 1)
        chunks = [(head, r, model, c, fits[model], a, b_sim) for c in np.array_split(seeds, jobs)]
        with ProcessPoolExecutor(max_workers=jobs) as ex:
            tabs = [t for part in ex.map(_sim_tables, chunks) for t in part]
        stack = np.stack([t.reindex(real_i.index).to_numpy() for t in tabs])      # (sims, rules, stats)
        share = (stack > real_i.to_numpy()[None]).mean(axis=0)
        shares[model] = pd.DataFrame(share, index=real_i.index, columns=list(COMPARE))
        shares[model + "_sim_mean"] = pd.DataFrame(np.nanmean(stack, axis=0), index=real_i.index,
                                                   columns=list(COMPARE))
    return shares, params


def position_matrix(p: np.ndarray) -> np.ndarray:
    return np.column_stack([positions(p, rule) for rule in rule_family()]).astype(float)


def daily_rf(dates: pd.DatetimeIndex) -> np.ndarray:
    """T-bill return earned from close t to close t+1: DTB3 (annual %, ffilled) x calendar days / 360."""
    rates = pd.read_csv(STORE / "rates" / "DTB3.csv")
    rates.columns = ["date", "rate"]
    rates["date"] = pd.to_datetime(rates["date"])
    rates["rate"] = pd.to_numeric(rates["rate"], errors="coerce")
    s = rates.set_index("date")["rate"].dropna()
    s = s.reindex(s.index.union(dates)).ffill().loc[dates]
    days = np.append(np.diff(dates.to_numpy()).astype("timedelta64[D]").astype(float), np.nan)
    return s.to_numpy() / 100.0 * days / 360.0


def snooping(p: np.ndarray, dates, pos: np.ndarray, n_boot: int) -> dict:
    y = np.append(p[1:] / p[:-1] - 1.0, np.nan)                    # simple return earned from t to t+1
    rf = daily_rf(dates)
    names = [r.name for r in rule_family()]
    out = {}
    for name, (s, e, _) in PERIODS.items():
        a, b = bounds(dates, s, e)
        b = min(b, len(p) - 1)
        yy, S = y[a:b], pos[a:b]
        for bench, f in (("out", performance_matrix(yy, S)),
                         ("buy_hold", performance_matrix(yy, S) - np.log1p(yy)[:, None])):
            res = snooping_test(f, n_boot=n_boot, seed=11)
            out[f"{name}|mean|{bench}"] = {**res.__dict__, "best_rule": names[res.best],
                                           "best_annual": res.stat * 252, "start": str(dates[a].date()),
                                           "end": str(dates[b - 1].date())}
    for name, (s, e) in SHARPE_PERIODS.items():
        a, b = bounds(dates, s, e)
        b = min(b, len(p) - 1)
        yy, S, r = y[a:b, None], pos[a:b], rf[a:b, None]
        ret = np.where(S == 0, r, yy * S)
        res = sharpe_test(ret - r, n_boot=n_boot, seed=12)
        hold_ex = (yy - r).ravel()
        out[f"{name}|sharpe|zero"] = {**res.__dict__, "best_rule": names[res.best],
                                      "best_annual": res.stat * np.sqrt(252),
                                      "buy_hold_annual": float(hold_ex.mean() / hold_ex.std(ddof=1) * np.sqrt(252)),
                                      "start": str(dates[a].date()), "end": str(dates[b - 1].date())}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-boot", type=int, default=500)
    ap.add_argument("--sims", type=int, default=500)
    ap.add_argument("--jobs", type=int, default=6)
    args = ap.parse_args()
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    summary: dict = {"last_date_used": LAST}
    for repaired in (True, False):
        close = load_gspc(STORE, repaired=repaired).loc[:LAST]
        dates, p = close.index, close.to_numpy(float)
        tag = "" if repaired else "_unrepaired"
        verdict = {}
        for name, (s, e, role) in PERIODS.items():
            if not repaired and not name.startswith("rep"):
                continue                                              # the repair only touches 1935
            a, b = bounds(dates, s, e)
            tab = bll_table(p, a, b)
            tab.to_csv(OUT / f"table_{name}{tag}.csv", index=False)
            avg = tab.set_index("rule")
            verdict[name] = {"start": str(dates[a].date()), "end": str(dates[b - 1].date()), "role": role,
                             **{f"{k}_average_t_buy_sell": float(avg.at[f"{k} average", "t_buy_sell"])
                                for k in ("VMA", "FMA", "TRB")},
                             **{f"{k}_average_buy_sell": float(avg.at[f"{k} average", "buy_sell"])
                                for k in ("VMA", "FMA", "TRB")},
                             "rules_t_buy_sell_above_1.96": int((tab["t_buy_sell"].iloc[:42] > 1.96).sum())}
            print(f"{name}{tag}: {time.time() - t0:.0f}s", flush=True)
        summary[f"tables{tag}"] = verdict
        pos = position_matrix(p)
        snoop = snooping(p, dates, pos, args.n_boot)
        if not repaired:
            snoop = {k: v for k, v in snoop.items() if k.startswith(("replication|", "rep_1928", "sharpe_1954"))}
        summary[f"snooping{tag}"] = snoop
        print(f"snooping{tag}: {time.time() - t0:.0f}s", flush=True)
        if repaired:
            summary["bootstrap"] = {}
            for name in NULL_PERIODS:
                s, e, _ = PERIODS[name]
                a, b = bounds(dates, s, e)
                b = min(b, len(p) - 1)
                real = bll_table(p, a, b)
                shares, params = bootstrap_shares(p, a, b, real, args.sims, args.jobs)
                for k, v in shares.items():
                    v.to_csv(OUT / f"bootstrap_{name}_{k}.csv")
                summary["bootstrap"][name] = {
                    "params": params, "sims": args.sims,
                    "averages": {m: shares[m].loc[[f"{k} average" for k in ("VMA", "FMA", "TRB")]].to_dict("index")
                                 for m in MODELS}}
                print(f"bootstrap {name}: {time.time() - t0:.0f}s", flush=True)
    verdicts = {}
    for name in ("replication", "out_of_sample"):
        t = summary["tables"][name]["VMA_average_t_buy_sell"]
        rc = summary["snooping"][f"{name}|mean|out"]["rc_p"]
        verdicts[name] = {"vma_average_t_above_1.96": bool(t > 1.96), "rc_p_below_0.05": bool(rc < 0.05),
                          "forecasts": bool(t > 1.96 and rc < 0.05)}
    summary["verdicts"] = verdicts
    summary["runtime_seconds"] = round(time.time() - t0)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, default=float), encoding="utf-8")
    print(json.dumps(verdicts, indent=1))
    return 0


if __name__ == "__main__":
    np.seterr(all="ignore")
    sys.exit(main())
