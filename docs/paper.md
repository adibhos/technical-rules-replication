# Do simple technical trading rules still work? A replication of Brock, Lakonishok and LeBaron (1992) with post-publication data and realistic execution

*Adib Hossain, Independent · December 2026 · code, data pipeline and every number below:
[github.com/adibhos/technical-rules-replication](https://github.com/adibhos/technical-rules-replication)*

## Abstract

Brock, Lakonishok and LeBaron (1992, "BLL") found that simple moving-average and trading-range break-out
rules forecast daily returns of the Dow Jones index, and that standard null models of returns could not
explain it. I re-run their rules and statistics on the S&P 500, pre-registering every test before touching the
data. **On 1928–1986 the result replicates strongly:** buy days beat sell days by 0.070% a day on average
across 18 moving-average rules (average t = 3.28), 32 of 42 rules are individually significant, random-walk,
AR(1) and GARCH-M bootstraps cannot produce the spread, and the best rule survives White's Reality Check for
data snooping (p = 0.002). **On 1987–2026, the 40 years after the paper's sample, it is gone:** the average
t-statistic is −0.36, no rule is significant, and the Reality Check p-value is 0.24. Even before 1987, the
rules did not reliably beat simply holding the index (p = 0.24). Traded long / cash on SPY over 1997–2026 with realistic fills and costs, the 200-day moving-average rule had a slightly higher Sharpe ratio than buy and hold (0.52 vs 0.46) and less than half its maximum drawdown, but the difference is not statistically distinguishable from zero, and random timing with the same exposure comes close.

## 1. Introduction

Technical analysis, forecasting prices from their own past, was long dismissed by academic finance as
incompatible with weak-form market efficiency. BLL changed that. Using 90 years of daily Dow closes, they
showed that two of the simplest rules in the trader's toolkit, moving-average crossovers and range
break-outs, separated days with high subsequent returns from days with low ones, and they used a then-novel
bootstrap to show that popular return models could not generate the pattern.

Two later lines of work qualify the finding. Sullivan, Timmermann and White (1999, "STW") pointed out that
the rules BLL tested were the survivors of decades of searching by practitioners, and that the best of a large
family of rules will look good by chance. Using White's (2000) Reality Check over a universe of 7,846 rules, they found
BLL's result survives that correction in-sample but not on the decade after BLL's data. McLean and Pontiff
(2016) found that published return predictors weaken after publication across the board.

This paper asks four pre-registered questions on the S&P 500, with data to November 2026:

1. Do BLL's rules and statistics reproduce on 1928–1986?
2. Can a random walk, AR(1) or GARCH-M process produce them?
3. Do they hold on 1987–2026, after publication?
4. Does the best rule survive a data-snooping test, and does the best-known rule, the 200-day moving average,
   pay as a real strategy on an ETF, after costs and with realistic order fills?

The protocol, including which results would count as "the rules forecast" and "the rule works", was committed
to the repository before any statistic was computed on real data.

## 2. Data, and what differs from BLL

| | BLL (as described by STW) | This study |
|---|---|---|
| Index | Dow Jones Industrial Average | S&P 500 (^GSPC, Yahoo) |
| Sample | 1897–1986 | 1928–1986 (replication), 1987–2026-11 (after publication) |
| Returns | daily log changes of the price index | the same: price index, no dividends |
| Traded test | none | SPY total return, 1994–2026, through an event-driven backtester |

**The paper itself has not been read for this study.** A copy could not be obtained in time; STW's
description of BLL's data and rule set is used instead (from STW's 1998 discussion paper). So this is a
replication of BLL's *method* on a different, broader index. No number from BLL's tables is quoted, and the
side-by-side comparison with BLL's tables is left for a revision. The S&P 500 is the only free daily index
series that reaches back before 1930; its history before the index's 1957 launch comes from narrower S&P
composites.

**Data quality.** A validator flags daily moves beyond 8% that reverse by at least 70% the next day. It flags
nine days. Seven sit in very volatile periods (October 1929, 1931–33, March 2020) and are kept. Two in 1935
(−10.5% and −8.3%, more than seven times the period's typical move, each fully reversed the next day in a calm
market) are treated as bad ticks and replaced by the geometric mean of their neighbours. Every result is also
run on the unrepaired series; none changes.

## 3. Rules and statistics

The rule family follows STW's description of the BLL universe, extended to a full grid of **42 rules**:

- **Variable-length moving average (VMA)**, 18 rules: short average of 1, 2 or 5 days, long average of 50, 150
  or 200 days, band of 0 or 1%. Each day is a buy day when the short average is above the long one by more
  than the band, a sell day when below by more than the band.
- **Fixed-length moving average (FMA)**, 18 rules: the same pairs, but only the day of a crossover is a signal,
  and the return over the next 10 days is recorded; signals inside a holding period are ignored.
- **Trading-range break-out (TRB)**, 6 rules: a buy signal when the close exceeds the maximum of the previous
  50, 150 or 200 closes (by the band), a sell signal below the minimum; 10-day holding period.

Every rule decides at the close using only closes to that day (tested for all 42 rules).

For each rule: the number of buy and sell days (or signals), the mean return after each, their difference,
and t-statistics t = (μ_buy − μ_sell) / √(σ²/N_buy + σ²/N_sell), with σ² the unconditional variance of the
same return horizon over the sample. Rules are summarised by family averages, as BLL do.

## 4. Replication, 1928–1986

| Family (average) | Buy | Sell | Mean buy | Mean sell | Buy − sell | t | Rules with t > 1.96 |
|---|---:|---:|---:|---:|---:|---:|---:|
| VMA, next day | 8,431 days | 5,296 days | 0.045% | −0.025% | 0.070% | **3.28** | 18 of 18 |
| FMA, 10 days | 120 signals | 126 | 0.64% | −0.42% | 1.07% | 1.98 | 9 of 18 |
| TRB, 10 days | 222 signals | 120 | 0.55% | −0.70% | 1.25% | 2.52 | 5 of 6 |

The pattern BLL describe is plainly there. On VMA buy days the S&P 500 rose at an annualised 11.4% (× 252);
on sell days it *fell* at 6.2%. Returns after buy days were positive 53.3% of the time, after sell days 48.5%.
Sell days were also more volatile, the asymmetry BLL emphasised: high volatility with low returns is hard to
square with a risk premium.

Within BLL's sub-periods (the first truncated to start in 1928) the moving-average rules are positive in each:
average t of 1.63 (1928–38), 1.90 (1939–mid 1962) and 2.15 (mid 1962–86). The break-out rules lose their
power after 1962 (t = −0.44).

## 5. Can a null model produce this?

Following BLL's bootstrap approach, I fit three models to the 1928–1986 returns, simulate 500 price series
from each, run all 42 rules on every series, and count how often the simulated statistic exceeds the real one.

| Null model (fitted to 1928–86) | VMA buy − sell | FMA | TRB | VMA sell-day volatility |
|---|---:|---:|---:|---:|
| Random walk (returns resampled) | 0.000 | 0.000 | 0.000 | 0.000 |
| AR(1), ρ = 0.028 | 0.000 | 0.002 | 0.000 | 0.000 |
| GARCH(1,1)-M, α = 0.081, β = 0.915 | 0.016 | 0.018 | 0.060 | 0.422 |

Share of 500 simulated series with a larger statistic than the real series.

Neither independent returns nor first-order autocorrelation comes close. GARCH-M, in which volatility clusters
and expected return rises with volatility, reproduces the high volatility of sell days (42% of simulations
exceed it) but not their low returns: under GARCH-M the high-volatility days should have *higher* expected
returns. This is the core of BLL's argument, and it reproduces on the S&P 500.

## 6. After publication, 1987–2026

| Family (average) | Mean buy | Mean sell | Buy − sell | t | Rules with t > 1.96 |
|---|---:|---:|---:|---:|---:|
| VMA | 0.030% | 0.040% | −0.010% | **−0.36** | 0 of 18 |
| FMA | 0.29% | 0.33% | −0.03% | −0.05 | 0 of 18 |
| TRB | 0.13% | 0.77% | −0.65% | −1.13 | 0 of 6 |

![t-statistics before and after 1987, and by decade](results/index/t_stats.png)

The effect has not just weakened; it has disappeared, and slightly reversed. Since 1987 the S&P 500 has done
a little *better* after sell signals than after buy signals. The by-decade panel (descriptive; not part of the
pre-registered tests) shows a positive average VMA t-statistic in every decade from the 1930s to the 1980s,
and none of the four decades since is significantly positive. The null models are now uninformative: 38–77%
of simulated series show a larger VMA spread than the real one.

The timing fits BLL's publication, but a single series cannot separate publication from other changes around
the same time: index futures and index funds, much lower trading costs, and faster information. The result is
consistent with McLean and Pontiff's publication effect, and with the simpler view that a predictable pattern
in the most-watched index in the world could not survive cheap trading.

## 7. Correcting for the search: Reality Check and SPA

Choosing the best of 42 rules and testing it as if it were the only one overstates its significance. Following
STW, each rule's daily performance is f = ln(1 + y·S) − ln(1 + y·S₀), where y is the next day's return, S the
rule's position (long, neutral or short) and S₀ the benchmark. White's Reality Check and Hansen's (2005) SPA
test whether the *best* rule beats the benchmark once the search is accounted for (stationary bootstrap, mean
block 10 days, 500 resamples).

| Period | Benchmark | Best rule | Best, annualised | Reality Check p | SPA p | Nominal p |
|---|---|---|---:|---:|---:|---:|
| 1928–1986 | out of the market | VMA(1,50,0) | 8.8% | **0.002** | 0.010 | 0.000 |
| 1987–2026 | out of the market | VMA(2,200,0) | 3.8% | **0.244** | 0.600 | 0.072 |
| 1987–1996 | out of the market | VMA(1,200,0) | 7.2% | 0.218 | 0.310 | 0.028 |
| 1928–1986 | buy and hold | VMA(1,50,0) | +4.6% | 0.242 | 0.316 | 0.100 |
| 1987–2026 | buy and hold | VMA(2,200,0) | −4.7% | 0.996 | 0.614 | 0.894 |

- **Before 1987 the best rule survives the search** against the "out of the market" benchmark that STW use,
  in the full period and in every sub-period except the 1930s (p = 0.07). This agrees with STW's finding on the
  Dow over BLL's sample.
- **After 1987 it does not**, in the full period or in STW's own out-of-sample decade (1987–96, p = 0.22),
  again matching STW's direction on the Dow.
- **Against buy and hold, no period passes**, not even 1928–1986. The rules are long or short; a rule that is
  short about 40% of the time gives up the market's upward drift on those days. Before 1987 the timing gain
  roughly paid for that, without clearly exceeding it.
- On risk-adjusted returns (rules earn the T-bill rate when neutral; data from 1954), the best rule's Sharpe
  ratio over 1954–86 was 0.47 against 0.16 for buy and hold, but the Reality Check p-value is 0.12 (SPA
  0.04). Over 1987–2026 the best rule's Sharpe is 0.13 against buy and hold's 0.39 (p = 0.88).

## 8. Trading the 200-day rule on SPY, 1994–2026

The statistical tests above use an untradable index, ignore costs, and let rules go short. The last question
is what an investor could have done with the best-known rule, the 200-day moving average, after its
publication. It was chosen before any data was looked at.

**Set-up.** VMA(1, 200, 0) on SPY's total-return closes: in the buy state hold 98% of equity in SPY, otherwise
cash earning the 3-month T-bill rate. Long / cash, not long / short. The decision is made at the close; a limit
order at the closing price rests through the next session and is repriced if unfilled, then crosses at the
open. Interactive Brokers tiered commissions, 1 bp spread and 1 bp slippage. The benchmark is buy and hold
through the same engine. The null is **random timing**: the same machinery with each day's state drawn from a
two-state Markov chain with the rule's own switching rates, so it is in the market about as often and trades
about as often, at random times (100 runs).

**A data problem, and a logged change.** The pre-registered start was 1994, the first year with 200 days of SPY
history. But SPY traded only about $14M a day in 1994–95; the pipeline's liquidity rules (a $50M minimum and a
1%-of-volume order cap) kept every run, buy and hold included, mostly in cash until 1997. The study was re-run
from 1997, logged as a change to the protocol. Both runs reach the same verdict.

| SPY 1997–2026 | 200-day rule | Buy and hold |
|---|---:|---:|
| Sharpe (excess over T-bills) | **0.52** | 0.46 |
| CAGR | 8.2% | 9.5% |
| Volatility | 12.1% | 18.4% |
| Maximum drawdown | **−21.0%** | −53.6% |
| Time in SPY | 76% | 100% |
| Costs ($1M start) | $82.7k | $0.3k |

![The 200-day rule on SPY and the random-timing null](results/traded_1997/spy_rule.png)

The pre-registered test needed three things: a Sharpe ratio above buy and hold's with the 90% bootstrap
interval of the difference above zero, a random-timing p-value below 0.05, and a lead that survives market
orders.

- **Sharpe difference:** +0.06, 90% interval [−0.18, 0.28]. **Not met.**
- **Random timing:** 4 of 100 random runs did at least as well, p = 0.0495. Met, only just. From 1994, p = 0.079.
- **Market orders:** 0.49 vs 0.47. Met, though costs rise from $83k to $109k.

**Verdict: the rule does not "work"** (2 of 3 from 1997; 1 of 3 in the pre-registered 1994 run). It is a sound
risk control: it earned slightly less than the market at two-thirds of the volatility and well under half the
drawdown. Almost all its lead comes from one episode, being in cash for most of 2008–09 (Sharpe 0.68 vs 0.50
over 2008–19, against 0.32 vs 0.30 before and 0.62 vs 0.63 since). Of all 18 moving-average rules, 10 beat buy
and hold on Sharpe ratio, the slow ones more often than the fast ones; choosing the best of them after the fact
is exactly the search section 7 corrects for.

## 9. Conclusion

BLL's result is real in the data they studied, and it reproduces on a broader index with the same methods:
moving-average and break-out rules separated good days from bad ones for six decades, by more than any of the
standard return models can explain, and by more than searching over rules can explain. It has not held since
1987. Traded on SPY after costs, the 200-day rule is a reasonable way to cut drawdowns, but its risk-adjusted advantage over buy and hold rests on one crash and is not statistically reliable.

The broader lesson is about evidence. A pattern can be statistically real, survive the best available
correction for data snooping, and still be a poor guide to the future, because the market that produced it
changed.

## Limitations

- **BLL's paper was not read**; their tables are not compared, their 26 rules are not separately identified
  within the 42, and their t-statistic definition is not verified against ours.
- **Different index and start date** (S&P 500 from 1928 rather than the Dow from 1897), price index only.
- **Data checks**: the two repaired 1935 closes and the seven accepted extreme days were not checked against
  a second source; the splicing of pre-1957 S&P history was not examined.
- **Resampling precision**: 500 bootstrap series and 500 Reality Check resamples (p-values near 0.05 are
  uncertain by about ±0.02); 100 random-timing runs (the 1997 p-value sits on the 0.05 threshold).
- **Execution realism**: passive limit fills on daily bars are optimistic (no queue position), checked with
  market orders; costs are linear and small at $1M.
- **One market.** International indices, which STW and others also studied, were not examined.

## Reproducing

```
pip install -e ".[dev]"
python scripts/download_data.py     # ^GSPC and T-bill rates (data stays local)
techrules run                       # SPY through the quantcore pipeline
python scripts/index_study.py       # Sections 4-7 (about 4 minutes)
python scripts/index_charts.py
python scripts/traded_study.py      # Section 8
```

The pre-registration is [docs/preregistration.md](preregistration.md); every result in it is reported in
`docs/results.md`.

## References

- Bollerslev, T. (1986). Generalized autoregressive conditional heteroskedasticity. *Journal of Econometrics*, 31(3).
- Brock, W., Lakonishok, J., LeBaron, B. (1992). Simple technical trading rules and the stochastic properties of stock returns. *Journal of Finance*, 47(5).
- Engle, R., Lilien, D., Robins, R. (1987). Estimating time varying risk premia in the term structure: the ARCH-M model. *Econometrica*, 55(2).
- Hansen, P. R. (2005). A test for superior predictive ability. *Journal of Business and Economic Statistics*, 23(4).
- McLean, R. D., Pontiff, J. (2016). Does academic research destroy stock return predictability? *Journal of Finance*, 71(1).
- Politis, D., Romano, J. (1994). The stationary bootstrap. *Journal of the American Statistical Association*, 89(428).
- Sullivan, R., Timmermann, A., White, H. (1999). Data-snooping, technical trading rule performance, and the bootstrap. *Journal of Finance*, 54(5).
- White, H. (2000). A reality check for data snooping. *Econometrica*, 68(5).
