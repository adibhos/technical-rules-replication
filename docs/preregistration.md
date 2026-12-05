# Pre-registration: do simple technical trading rules still work?

Written and committed on 2026-12-04, **before any run on real data**. No statistic in this study has been
computed on ^GSPC or SPY yet; only synthetic data has been used (the unit tests). The data-quality screen of
^GSPC (which days quantcore's rule I04 flags, see `src/techrules/data.py`) was looked at to build the series,
which meant seeing nine daily moves and nothing else. Any later change is logged at the bottom with its date
and reason, and every pre-registered result is reported, whatever it shows.

## Question

Brock, Lakonishok and LeBaron (1992, "BLL") reported that simple moving-average and trading-range break-out
rules forecast the Dow Jones index. Sullivan, Timmermann and White (1999, "STW") asked whether that survives
the search over rules (data snooping). This study asks four things:

1. **Replication.** With BLL's rules and statistics on 1928–1986, does the S&P 500 show what BLL reported?
2. **Bootstrap.** Can a random walk, an AR(1) or a GARCH-M process produce the same statistics?
3. **After publication.** Does it still hold on 1987–2026, data BLL could not have seen?
4. **Snooping and trading.** Does the best rule survive White's Reality Check and Hansen's SPA, and does the
   classic 200-day rule, traded on SPY with realistic costs and fills, beat buy and hold or random timing?

## What is not the same as BLL

- **Index.** BLL used daily closes of the Dow Jones Industrial Average from 1897 (per STW's description,
  `../papers/STW1999_notes.md`; BLL itself not yet read). This study uses the S&P 500 (^GSPC, Yahoo), the
  longest free daily index series, which starts on 1927-12-30. So part 1 replicates BLL's **method** on a
  different, broader index over a shorter span; numbers are not expected to match exactly.
- **Paper not yet read.** The BLL PDF is requested (`NEEDS_YOU.md` #2). Until it arrives the rule set is the
  one STW describe for the BLL universe (App. A.2). When it arrives: BLL's own rule list, sample periods and
  table layout are checked against this document; any difference is logged below, and BLL's numbers are put
  side by side with ours. No BLL number is quoted anywhere until it has been read from the paper.
- **Data repair.** Two 1935 closes are treated as bad ticks and replaced (`data.py`; reasons there). The
  repaired series is primary; the unrepaired series is run as a robustness check and reported.

## Rules (`src/techrules/rules.py`)

The primary family is **42 rules**, a superset of BLL's 26 as STW describe it:

- **VMA** (variable-length moving average): short MA ∈ {1, 2, 5} days, long MA ∈ {50, 150, 200}, band ∈
  {0, 1%}: 18 rules. Buy state when the short MA is above the long MA by more than the band, sell state when
  below by more than the band, no state inside the band.
- **FMA** (fixed-length MA): the same 18 combinations; a signal on the day the short MA crosses the long MA
  (through the band), then the position is held for 10 days, and signals inside the hold are ignored.
- **TRB** (trading-range break-out): buy when the close is above the maximum of the previous 50 / 150 / 200
  closes (by more than the band), sell when below the minimum; band ∈ {0, 1%}; 10-day hold: 6 rules.

Each rule decides at the close of day t using closes up to t only (a unit test checks this for all 42).
When BLL's list is read, the BLL 26 are marked as a subset and all statistics are reported for both.

## Statistics (`src/techrules/stats.py`)

For each rule and period, as BLL report them: number of buy and sell days (VMA) or signals (FMA, TRB);
mean next-day log return on buy days, on sell days, and buy − sell; the fraction of buy and sell days with a
positive return; and t-statistics

    t_buy = (μ_buy − μ) / sqrt(σ²/N_buy + σ²/N),   t_buy−sell = (μ_buy − μ_sell) / sqrt(σ²/N_buy + σ²/N_sell)

with μ and σ² the unconditional mean and variance of daily log returns in the period. FMA and TRB use the
10-day return after each signal. Averages across the VMA, FMA and TRB rules are reported as BLL do. If BLL
define the t-statistics differently, their definition is added and both are reported.

## Periods

All on ^GSPC daily closes; every rule needs 200 closes of history, so signals start in October 1928.

| Part | Period | Role |
|---|---|---|
| Replication | 1928-10 to 1986-12-31 | primary for question 1 |
| Replication subperiods | 1928-10 to 1938-12, 1939-01 to 1962-06, 1962-07 to 1986-12 | BLL's / STW's cut points, first one truncated |
| Out of sample | 1987-01-01 to the last full month of data | primary for question 3 |
| Out-of-sample subperiods | 1987–1996 (STW's), 1997 to end | secondary |
| Traded | SPY, 1994-01-03 (first session with 200 days of history) to the last full month | question 4 |

## Bootstrap nulls (`src/techrules/nulls.py`), question 2

For each period (replication and out of sample), the null models are fitted to that period's daily log
returns: **random walk** (returns resampled with replacement), **AR(1)** (OLS; residuals resampled) and
**GARCH(1,1)-M** (quasi-maximum likelihood; standardised residuals resampled). **500 simulated price paths**
per model, seed fixed. All 42 rules are run on every path. Reported per rule and for the family averages: the
share of simulated paths whose buy mean, sell mean, buy − sell difference and buy and sell standard
deviations are larger than on the real series (BLL's layout). A small share for buy − sell means the null
model cannot produce the rule's forecasting power.

## Data-snooping tests (`src/techrules/reality_check.py`), question 4a

Following STW: performance f_k,t = ln(1 + y_t+1 S_k,t) − ln(1 + y_t+1 S_0), y the simple next-day return,
S ∈ {1, 0, −1}; mean block 10 (q = 0.1) in the stationary bootstrap; B = 500; seed fixed.

- **Mean criterion, benchmark S_0 = 0 (always out), as STW:** RC p, SPA p (consistent) and the nominal p of
  the best rule, on the 42-rule family. Every period above. Primary.
- **Mean criterion, benchmark buy and hold (S_0 = 1):** the same, secondary. A rule now has to beat being
  invested, which is the question an investor faces.
- **Sharpe criterion (STW Table V):** a rule earns y when long, −y when short and the 3-month T-bill rate
  (FRED DTB3, daily = annual rate / 360) when neutral; statistic = daily Sharpe ratio of excess returns.
  DTB3 starts in 1954, so this criterion is reported from 1954-01 (inside the replication period) and for the
  whole out-of-sample period.

**Verdicts for questions 1 and 3.** For each of the replication and out-of-sample periods:
the rules "forecast" in that period if the VMA family average buy − sell difference has t > 1.96 **and** the
RC p-value (mean criterion, S_0 = 0) is below 0.05. Both conditions, and each separately, are reported.

## Traded on SPY (`src/techrules/strategy.py`), question 4b

- **Primary rule: VMA(1, 200, 0)**, the 200-day moving-average rule, chosen before any data was looked at
  because it is the best-known form of these rules. Long / cash, not long / short.
- Through the quantcore engine: buy state → 98% of equity in SPY (adjusted, total return), else cash; 5%
  rebalance band; the rule decides at the close; **limit orders** at the signal close, repriced 10 bp per
  unfilled session up to 3 times then a market order at the next open; IBKR tiered commissions, 1 bp spread,
  1 bp slippage. Cash earns DTB3 (`backtest.cash_rate_file`). Starting capital $1M.
- The engine's drawdown and daily-loss overlays are **switched off** (set to 1.0 in `config/pipeline.yaml`):
  a REDUCE state blocks new entries, which would stop the rule re-entering after a fall and would make buy
  and hold flatten in 2008. Other risk limits stay (no leverage, order and liquidity checks).
- **Benchmark:** buy and hold SPY through the same engine (98% invested, same costs).
- **Random-timing null:** `RandomTimingStrategy`, 100 runs with seeds 1–100. It switches between SPY and cash
  as a two-state Markov chain with the rule's own switching rates over the trailing 1,260 sessions, so it
  holds SPY about as often and trades about as often, at random times. p = share of runs with a Sharpe ratio
  at least the rule's.
- **Reported:** CAGR, annualised volatility, Sharpe ratio (excess over T-bills, daily, × √252), maximum
  drawdown, time in market, number of trades, total costs; equity curves; by subperiod 1994–2007, 2008–2019,
  2020 to end.
- **Variants (secondary):** the same with next-open market orders; cash at 0%; all 18 VMA rules (Sharpe and
  maximum drawdown table, with the count that beat buy and hold, noting that picking the best of 18 is
  exactly the snooping question 4a addresses).

**Verdict for question 4b.** The 200-day rule "works" on SPY if **all three** hold: (1) its Sharpe ratio is
above buy and hold's, with the 90% stationary-bootstrap interval of the difference (daily returns, mean
block 10, B = 1,000) above zero; (2) random-timing p < 0.05; (3) with market orders its Sharpe is still
above buy and hold's. A lower maximum drawdown alone does not count as "works"; it is reported separately.

## What will not be done

No rule, parameter, period or criterion will be added or chosen after seeing results without being logged
below as a change, and the pre-registered version will be reported next to it. No short selling in the
traded part. No intraday data. No transaction-cost model for the 1928–1986 index (the index is not
tradable; parts 1–3 are statistical tests, as in BLL).

## Changes

- **2026-12-04, after the pre-registered part-5 run (results seen):** SPY traded only about $14M a day (median)
  in 1994 and 1995 and $51M in 1996. The pipeline marks it ineligible until late 1996 (the $50M liquidity
  filter), and the engine's 1%-of-daily-volume order cap limits a $1M book to about a tenth of its target in
  1994–95. So every run, **buy and hold included**, sat mostly in cash for 1994–96 and placed hundreds of small
  top-up orders (buy and hold: 650 fills by 1999, about 8 after). That is a data artefact, not a property of the
  rule. **Added:** the same part-5 study, unchanged except that it starts on 1997-01-02, the first session of
  the first full year in which SPY is eligible every day. Both are reported; the 1994 run stays the
  pre-registered one and its verdict is reported first.
