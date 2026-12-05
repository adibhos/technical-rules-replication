# Results

Run on 2026-12-04, as set out in [`preregistration.md`](preregistration.md) (committed before any statistic
on real data, commit fbad536). Data: ^GSPC daily closes (Yahoo) to 2026-11-30, repaired series (two 1935
closes) unless marked; SPY through the quantcore pipeline. Raw outputs: [`results/index/`](results/index/),
[`results/traded/`](results/traded/). Scripts: `scripts/index_study.py` (4 minutes), `scripts/traded_study.py`,
`scripts/index_charts.py`.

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

## 5. Traded on SPY, 1994–2026

(To be added when `scripts/traded_study.py` finishes.)

## Not checked

- **BLL's own tables**: not read; no side-by-side comparison, BLL 26 not marked, t-statistic definition not
  verified. The index is the S&P 500, not BLL's Dow, and starts in 1928, not 1897.
- The two repaired 1935 closes and the seven accepted extreme days were not checked against a second source.
- Yahoo's ^GSPC history before the S&P 500's 1957 launch must come from earlier, narrower S&P composites; how it was spliced was not checked.
- The by-decade chart is descriptive and was not pre-registered.
- The null-model shares use 500 series (resolution 0.002); RC / SPA use B = 500 (p-values ±0.02 near 0.05).
- The long/short statistics ignore costs and the T-bill rate on neutral days (as BLL and STW's mean
  criterion do); only the Sharpe criterion and part 5 include them.
