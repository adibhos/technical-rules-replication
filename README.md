# Do simple technical trading rules still work?

A replication of Brock, Lakonishok and LeBaron (1992), "Simple Technical Trading Rules and the Stochastic
Properties of Stock Returns", *Journal of Finance* 47(5). It uses post-publication data, the data-snooping
tests of Sullivan, Timmermann and White (1999), and execution through a realistic backtesting engine.

[![CI](https://github.com/adibhos/technical-rules-replication/actions/workflows/ci.yml/badge.svg)](https://github.com/adibhos/technical-rules-replication/actions/workflows/ci.yml)

**Paper:** [docs/paper.pdf](docs/paper.pdf) (6 pages). Every test was pre-registered in
[docs/preregistration.md](docs/preregistration.md) before any real-data run; all results are in
[docs/results.md](docs/results.md).

## Results

- **1928–1986, S&P 500: the pattern replicates.** Buy days beat sell days by 0.070% a day across 18
  moving-average rules (average t = 3.28); 32 of 42 rules are significant; random-walk, AR(1) and GARCH-M
  bootstraps cannot produce it; the best rule survives White's Reality Check (p = 0.002).
- **1987–2026: it is gone.** Average t = −0.36, no rule significant, Reality Check p = 0.24.
- **Against buy and hold, no period passes**, not even before 1987 (p = 0.24).
- **Traded on SPY 1997–2026** (200-day rule, long / cash, limit orders, IBKR costs, T-bill cash): Sharpe 0.52
  vs 0.46 for buy and hold, maximum drawdown −21% vs −54%, but the difference is not statistically reliable
  (90% interval [−0.18, 0.28]) and random timing with the same exposure comes close (p = 0.0495).

![t-statistics before and after 1987](docs/results/index/t_stats.png)

**Not yet done:** BLL's paper itself has not been read, so their tables are not compared side by side. The
index is the S&P 500 from 1928, not BLL's Dow from 1897.

Built on the shared [quant-core](https://github.com/adibhos/quant-core) package (index-level data path,
backtester, IBKR cost model, bootstrap tools).

## Layout

```
src/techrules/
  rules.py          VMA / FMA / TRB rule family (42 rules), positions; no look-ahead (tested)
  stats.py          buy-day / sell-day statistics and t-tests in BLL's table layout
  nulls.py          bootstrap null models: random walk, AR(1), GARCH(1,1)-M (QMLE)
  reality_check.py  White's Reality Check and Hansen's SPA across the rule family
  data.py           ^GSPC through quantcore's index path, with the documented repairs
  strategy.py       a VMA rule traded long / cash on SPY through the quantcore engine, and its null
tests/              pytest suite on synthetic data, no network
scripts/            download_data, index_study (parts 1-4), traded_study (part 5), charts, build_paper
```

## Reproducing

```
pip install -e ".[dev,note]"
python scripts/download_data.py && techrules run
python scripts/index_study.py && python scripts/index_charts.py
python scripts/traded_study.py --start 1997-01-02 --out docs/results/traded_1997 && python scripts/traded_charts.py
python scripts/build_paper.py
```

## Licence and citation

MIT ([LICENSE](LICENSE)). To cite, see [CITATION.cff](CITATION.cff).
