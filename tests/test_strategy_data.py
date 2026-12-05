"""The traded rule through the quantcore engine, and the data repairs (synthetic data, no network)."""

from dataclasses import replace
from functools import partial

import numpy as np
import pandas as pd
import pytest
from quantcore.data.calendar import trading_sessions
from quantcore.data.panel import PricePanel
from quantcore.engine.backtest import Backtester, with_backtest

from techrules.data import SUSPECT, repair
from techrules.rules import Rule, vma_state
from techrules.strategy import BuyAndHold, RandomTimingStrategy, RuleStrategy, load_config


def panel(seed=0, start="2010-01-04", end="2016-12-30"):
    dates = trading_sessions(start, end)
    rng = np.random.default_rng(seed)
    n = len(dates)
    regime = np.sin(np.arange(n) / 120.0)                         # slow trends the 200-day rule can follow
    logp = np.cumsum(0.0006 * np.sign(regime) + rng.normal(0, 0.008, n))
    px = pd.DataFrame({"SPY": 100 * np.exp(logp)}, index=dates)
    true = pd.DataFrame(True, index=dates, columns=px.columns)
    return PricePanel(adj_close=px, close=px, adj_high=px * 1.005, adj_low=px * 0.995,
                      log_returns=np.log(px).diff(), dollar_volume=px * 1e9, genuine=true, eligible=true,
                      large_move=~true), pd.Series({"SPY": "ETF"})


PANEL, GROUPS = panel()
CFG = load_config("config/pipeline.yaml")
CFG = with_backtest(CFG, start=str(PANEL.close.index[260].date()), benchmark="none")
CFG = replace(CFG, backtest=replace(CFG.backtest, cash_rate_file=None))


@pytest.fixture(scope="module")
def runs():
    return {name: Backtester(CFG, PANEL, GROUPS, strategy_factory=f).run()
            for name, f in (("rule", RuleStrategy), ("hold", BuyAndHold),
                            ("null", partial(RandomTimingStrategy, seed=1)))}


def test_rule_holds_the_etf_exactly_in_its_buy_state(runs):
    d = runs["rule"].daily
    invested = (d["gross"] > 0.5 * d["equity"]).to_numpy()
    px = PANEL.adj_close["SPY"].to_numpy()
    state = vma_state(px, Rule("VMA", 1, 200, 0.0))
    idx = PANEL.adj_close.index.get_indexer(d.index)
    expected = state[idx - 1] == 1                                # decided at the previous close
    agree = (invested[5:] == expected[5:]).mean()
    assert agree > 0.95                                          # fills lag a day or two when limits miss


def test_never_levered_and_hold_is_always_in(runs):
    for r in runs.values():
        assert (r.daily["gross"] <= 1.0001 * r.daily["equity"]).all()
    h = runs["hold"].daily
    assert (h["gross"].iloc[5:] > 0.9 * h["equity"].iloc[5:]).all()


def test_null_switches_with_similar_exposure(runs):
    def exposure(r):
        d = r.daily
        return (d["gross"] > 0.5 * d["equity"]).mean()
    assert abs(exposure(runs["null"]) - exposure(runs["rule"])) < 0.3
    fills = runs["null"].fills
    assert len(fills) > 4


def test_repair_replaces_only_the_listed_days():
    idx = pd.to_datetime(["1935-04-15", "1935-04-16", "1935-04-17", "1935-08-15", "1935-08-16", "1935-08-19"])
    close = pd.Series([9.0, 8.0, 9.0, 11.0, 10.0, 11.0], index=idx)
    out = repair(close)
    assert out.iloc[1] == pytest.approx(9.0) and out.iloc[4] == pytest.approx(11.0)
    assert (out.drop(pd.to_datetime(list(SUSPECT))) == close.drop(pd.to_datetime(list(SUSPECT)))).all()


def test_trade_config_rejects_event_rules():
    from techrules.strategy import TradeConfig
    with pytest.raises(ValueError):
        _ = TradeConfig(kind="FMA").rule
