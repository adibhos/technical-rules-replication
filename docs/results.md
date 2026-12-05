# Results

Run on 2026-12-04, as set out in [`preregistration.md`](preregistration.md) (committed before any statistic
on real data, commit fbad536). Data: ^GSPC daily closes (Yahoo) to 2026-11-30, repaired series (two 1935
closes) unless marked; SPY through the quantcore pipeline. Raw outputs: [`results/index/`](results/index/),
[`results/traded/`](results/traded/). Scripts: `scripts/index_study.py` (4 minutes), `scripts/traded_study.py`,
`scripts/index_charts.py`.

**Part 5 has two runs.** The pre-registered run starts in 1994; SPY was too illiquid in 1994–96 for the
pipeline's liquidity rules, which kept every run, buy and hold included, mostly in cash. A run from 1997 was
added and logged as a change in the pre-registration; both are reported.

**BLL's paper has not been read yet** (requested). So nothing here is compared with BLL's own numbers, the
BLL 26 are not yet marked inside the 42-rule family, and the t-statistic definition is ours (see the
pre-registration). The comparisons with STW use numbers transcribed from STW's discussion-paper version
([`../papers/STW1999_notes.md`](../../papers/STW1999_notes.md) in the workspace, not in this repo).

## Verdicts (pre-registered)

| Period | VMA average t (buy − sell) > 1.96 | Reality Check p < 0.05 (mean, vs out of market) | Rules forecast? |
|---|---|---|---|
| 1928-10 → 1986 | **3.28: yes** | **0.002: yes** | **Yes** |
| 1987 → 2026-11 | **−0.36: no** | **0.244: no** | **No** |

The pattern BLL documented is there in the S&P 500 before 1987, strongly, and survives the search over 42
rules. After 1987 it is gone: on average buy days were followed by slightly *lower* returns than sell days.

![t-statistics](results/index/t_stats.png)

## 1. Replication, 1928–1986

| Family (average of the rules) | Buy days / signals | Sell | Mean buy | Mean sell | Buy − sell | t (buy − sell) | Rules with t > 1.96 |
|---|---:|---:|---:|---:|---:|---:|---:|
| VMA (18 rules, next day) | 8,431 | 5,296 | 0.045% | −0.025% | 0.070% | 3.28 | 18 of 18 |
| FMA (18, 10 days after a cross) | 120 | 126 | 0.64% | −0.42% | 1.07% | 1.98 | 9 of 18 |
| TRB (6, 10 days after a break-out) | 222 | 120 | 0.55% | −0.70% | 1.25% | 2.52 | 5 of 6 |

Log returns. 32 of the 42 rules have t > 1.96. Buy days were followed by positive returns 53.3% of the time and
sell days 48.5% (VMA averages). Annualised (× 252), the VMA buy-day mean is 11.4% and the sell-day mean −6.2%.

- **Subperiods** (VMA / FMA / TRB average t): 1928–38: 1.63 / 1.24 / 2.63; 1939–62/06: 1.90 / 1.01 / 0.85;
  1962/07–86: 2.15 / 1.56 / −0.44. The effect is in every subperiod for the moving-average rules, weaker
  inside each than over the whole (shorter samples); the break-out rules lose it after 1962.
- **Unrepaired series** (robustness): VMA average t 3.17 instead of 3.28; 32 rules still above 1.96. The
  two repaired 1935 closes do not drive the result.

## 2. Can a null model produce this?

Share of 500 simulated series (fitted to 1928–1986) whose statistic is **larger** than the real one; family
averages. Small numbers for buy − sell mean the model cannot produce the rules' forecasting power.

| Null model | VMA: buy − sell | FMA | TRB | VMA: sell-day mean | VMA: sell-day sd |
|---|---:|---:|---:|---:|---:|
| Random walk (bootstrap) | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 |
| AR(1) (ρ = 0.028) | 0.000 | 0.002 | 0.000 | 1.000 | 0.000 |
| GARCH(1,1)-M (α = 0.081, β = 0.915, λ = 0.059) | 0.016 | 0.018 | 0.060 | 0.926 | 0.422 |

None of the three reproduces the buy − sell spread, as BLL concluded for their data (their conclusion as STW
summarise it; BLL's own tables not yet read). GARCH-M comes closest: it generates the high volatility of
sell days (42% of its series have a higher sell-day sd), but not their low returns.

After 1987 the same test is uninformative in the other direction: 63% (random walk), 38% (AR(1)) and 77%
(GARCH-M) of simulated series have a larger VMA buy − sell spread than the real one.

## 3. After publication, 1987–2026

| Family | Mean buy | Mean sell | Buy − sell | t | Rules with t > 1.96 |
|---|---:|---:|---:|---:|---:|
| VMA | 0.030% | 0.040% | −0.010% | −0.36 | 0 of 18 |
| FMA | 0.29% | 0.33% | −0.03% | −0.05 | 0 of 18 |
| TRB | 0.13% | 0.77% | −0.65% | −1.13 | 0 of 6 |

- 1987–1996 (STW's out-of-sample decade): VMA −0.31, FMA 0.64, TRB −1.26; 3 rules above 1.96.
  1997–2026: −0.28, −0.38, −0.80; none.
- By decade (descriptive, chart above): the VMA average t is positive in every decade from the 1930s to the
  1980s and is −1.31 (1990s), 0.51 (2000s), −2.08 (2010s) and −0.34 (2020s) afterwards. The break came around
  publication, but one series cannot say whether publication caused it or the market changed for other
  reasons (lower trading costs, index funds and futures from the 1980s).

## 4. Data snooping: Reality Check and SPA

Stationary bootstrap, mean block 10, B = 500. "Best" is the best of 42 by the criterion. Mean criterion
annualised (× 252) from the mean of f.

| Period | Benchmark | Best rule | Best (annual) | RC p | SPA p | Nominal p |
|---|---|---|---:|---:|---:|---:|
| 1928–1986 | out of market | VMA(1,50,0) | 8.8% | **0.002** | 0.010 | 0.000 |
| 1928–1938 | out of market | TRB(1,50,0.01) | 21.9% | 0.072 | 0.006 | 0.000 |
| 1939–1962/06 | out of market | VMA(1,50,0) | 8.4% | 0.010 | 0.036 | 0.004 |
| 1962/07–1986 | out of market | VMA(1,50,0) | 8.3% | 0.004 | 0.004 | 0.000 |
| 1987–2026 | out of market | VMA(2,200,0) | 3.8% | **0.244** | 0.600 | 0.072 |
| 1987–1996 | out of market | VMA(1,200,0) | 7.2% | 0.218 | 0.310 | 0.028 |
| 1997–2026 | out of market | VMA(5,150,0) | 3.4% | 0.420 | 0.830 | 0.136 |
| 1928–1986 | buy and hold | VMA(1,50,0) | +4.6% over B&H | 0.242 | 0.316 | 0.100 |
| 1987–2026 | buy and hold | VMA(2,200,0) | −4.7% vs B&H | 0.996 | 0.614 | 0.894 |

Sharpe criterion (rules earn T-bills when neutral; benchmark Sharpe 0):

| Period | Best rule | Best Sharpe | Buy-and-hold Sharpe | RC p | SPA p | Nominal p |
|---|---|---:|---:|---:|---:|---:|
| 1954–1986 | FMA(5,150,0) | 0.47 | 0.16 | 0.116 | 0.044 | 0.002 |
| 1987–2026 | VMA(2,200,0) | 0.13 | 0.39 | 0.880 | 0.858 | 0.140 |

- **Before 1987 the best rule survives the search** against the out-of-market benchmark in every subperiod but
  the 1930s (RC p 0.072 there, SPA 0.006). This matches STW's finding for the Dow over BLL's period
  (their BLL-universe Sharpe Reality Check p-values were 0.000–0.147 by subperiod, transcribed).
- **Against buy and hold, no period passes** (RC p 0.242 before 1987). The rules were long/short; a rule that
  is short about 40% of the time gives up the market's drift on those days, and before 1987 its timing gain
  roughly matched that cost rather than clearly exceeding it.
- **After 1987 nothing passes anything.** The best of 42 by mean return earns 3.8% a year against being out of
  the market, less than buy and hold (whose excess-return Sharpe, 0.39, is three times the best rule's).
  STW report the same kind of collapse for 1987–1996 on the Dow (BLL-universe Sharpe 0.28, RC p 0.721).
- Unrepaired series: replication RC p 0.002, SPA 0.014; unchanged conclusions.

## 5. Traded on SPY

VMA(1,200,0), long / cash, through the quantcore engine: limit orders at the signal close, IBKR costs (1 bp
spread, 1 bp slippage), cash at T-bills, $1M start, engine drawdown overlays off. Sharpe ratios are excess over
T-bills (daily × √252). Outputs: [`results/traded/`](results/traded/) (1994),
[`results/traded_1997/`](results/traded_1997/) (1997).

### Verdict: the 200-day rule does not "work" on SPY (pre-registered: 1 of 3; from 1997: 2 of 3)

| Pre-registered criterion | 1994 start (pre-registered) | 1997 start (added) |
|---|---|---|
| Sharpe above buy and hold, 90% bootstrap interval of the difference above 0 | 0.51 vs 0.46, [−0.15, 0.26]: **no** | 0.52 vs 0.46, [−0.18, 0.28]: **no** |
| Random-timing p < 0.05 (100 runs) | 0.079: **no** | 0.0495 (4 of 100 runs at least as good): yes, just |
| With market orders, Sharpe still above buy and hold | 0.48 vs 0.46: yes | 0.49 vs 0.47: yes |

![SPY](results/traded_1997/spy_rule.png)

### 1997–2026 in detail

| | 200-day rule | Buy and hold |
|---|---:|---:|
| Sharpe (excess over T-bills) | **0.52** | 0.46 |
| CAGR | 8.2% | 9.5% |
| Volatility | 12.1% | 18.4% |
| Maximum drawdown | **−21.0%** | −53.6% |
| Time in SPY | 76% | 100% |
| Fills | 199 | 12 |
| Costs ($1M start) | $82.7k | $0.3k |

- **Sub-periods** (Sharpe, rule vs hold): 1997–2007 0.32 vs 0.30; 2008–2019 0.68 vs 0.50; 2020–2026 0.62 vs
  0.63. The whole lead is 2008–09: the rule was in cash for most of the crash.
- **Next-open market orders:** 0.49 vs 0.47; costs $109k instead of $83k. **Cash at 0%:** 0.48 vs 0.46.
- **All 18 VMA rules** (secondary): 10 of 18 have a higher Sharpe than buy and hold, ranging from 0.28
  (VMA(1,50,0)) to 0.62 (VMA(5,200,0.01)). Picking the best of 18 after the fact is the snooping problem of
  section 4; the slow rules (150 and 200 days) do better than the 50-day ones, which trade three times as
  often.
- **1994 start (pre-registered):** the same picture (0.51 vs 0.46), but 1994–96 is mostly cash for every run.

The rule earns slightly less than buy and hold but with two-thirds of the volatility and well under half the
drawdown, so its Sharpe ratio is a little higher. The difference is not statistically distinguishable from
zero over 30 years, and random timing with the same exposure comes close (4 of 100 random runs did at least
as well). It is consistent with sections 3 and 4: whatever timing value the rule has after 1987 is too weak to
separate from luck.

## Not checked

- **BLL's own tables**: not read; no side-by-side comparison, BLL 26 not marked, t-statistic definition not
  verified. The index is the S&P 500, not BLL's Dow, and starts in 1928, not 1897.
- The two repaired 1935 closes and the seven accepted extreme days were not checked against a second source.
- Yahoo's ^GSPC history before the S&P 500's 1957 launch must come from earlier, narrower S&P composites; how it was spliced was not checked.
- The by-decade chart is descriptive and was not pre-registered.
- The null-model shares use 500 series (resolution 0.002); RC / SPA use B = 500 (p-values ±0.02 near 0.05).
- Part 5: passive limit fills on daily bars are optimistic (no queue position); the market-order runs are the
  check. 100 random-timing runs give a p-value resolution of about 0.01; the 1997 p (0.0495) sits on the
  threshold. SPY is a total-return series from Yahoo, not cross-checked.
- The long/short statistics ignore costs and the T-bill rate on neutral days (as BLL and STW's mean
  criterion do); only the Sharpe criterion and part 5 include them.
