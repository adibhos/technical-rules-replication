# Do simple technical trading rules still work?

A replication of Brock, Lakonishok and LeBaron (1992), "Simple Technical Trading Rules and the Stochastic
Properties of Stock Returns", *Journal of Finance* 47(5). It uses post-publication data, the data-snooping
tests of Sullivan, Timmermann and White (1999), and execution through a realistic backtesting engine.

**Status:** code and tests are complete. The study is pre-registered in [docs/preregistration.md](docs/preregistration.md)
and has not yet been run on real data.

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
```

## Licence and citation

MIT ([LICENSE](LICENSE)). To cite, see [CITATION.cff](CITATION.cff).
