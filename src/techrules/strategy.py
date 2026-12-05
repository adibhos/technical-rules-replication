"""A VMA rule traded long / cash on an ETF through the quantcore engine (study part 5).

At each close the rule's state is computed from the ETF's total-return (adjusted) closes up to that day:
buy state -> hold ``weight * (1 - cash_buffer)`` of equity in the ETF; sell state or inside the band ->
cash (earning the configured cash rate). The engine fills the change the next session (limit orders or
next-open market orders, by config), with IBKR costs. Long / cash, not long / short: shorting the index
is not what a retail implementation of these rules would do, and borrow costs would dominate.

``RandomTimingStrategy`` is the null: the same sizing, fills and costs, but the state each day comes from
a two-state Markov chain with the switching rates of the real rule over the trailing history. It holds
the ETF about as often and switches about as often, at random times.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from quantcore.config import PipelineConfig
from quantcore.config import load_config as _load_config
from quantcore.strategies.base import BookView, MarketSnapshot, PositionTarget, Strategy, StrategyOutput

from .rules import Rule, vma_state


@dataclass(frozen=True)
class TradeConfig:
    symbol: str = "SPY"
    kind: str = "VMA"
    short: int = 1
    long: int = 200
    band: float = 0.0
    weight: float = 1.0
    cash_buffer: float = 0.02
    rebalance_band: float = 0.05

    @property
    def rule(self) -> Rule:
        if self.kind != "VMA":
            raise ValueError("the traded strategy uses VMA rules only")
        return Rule("VMA", self.short, self.long, self.band)


@dataclass(frozen=True)
class RulesConfig(PipelineConfig):
    trade: TradeConfig = field(default_factory=TradeConfig)


def load_config(path: str | Path | None = None) -> RulesConfig:
    return _load_config(path, cls=RulesConfig)


class RuleStrategy(Strategy):
    name = "vma_rule"

    def __init__(self, cfg: RulesConfig):
        self.cfg, self.tc = cfg, cfg.trade
        self.rule = self.tc.rule

    def is_long(self, snapshot: MarketSnapshot) -> bool | None:
        px = snapshot.history(self.rule.long + 2).adj_close[self.tc.symbol].dropna().to_numpy(float)
        if len(px) < self.rule.long:
            return None
        return bool(vma_state(px, self.rule)[-1] == 1)

    def on_bar(self, snapshot: MarketSnapshot, book: BookView) -> StrategyOutput:
        sym, tc = self.tc.symbol, self.tc
        close = snapshot.close([sym]).get(sym, np.nan)
        if not np.isfinite(close) or close <= 0:
            return StrategyOutput(snapshot.as_of, [])
        long = self.is_long(snapshot)
        if long is None:
            return StrategyOutput(snapshot.as_of, [])
        target = float(np.trunc((tc.weight if long else 0.0) * (1.0 - tc.cash_buffer) * book.capital / close))
        held = book.positions.get(sym, {}).get(sym, 0.0)
        diag = pd.DataFrame([{"symbol": sym, "long": long, "target": target, "held": held}])
        if target == held:
            return StrategyOutput(snapshot.as_of, [], diag)
        if target and held and abs(target - held) * close < tc.rebalance_band * book.capital:
            return StrategyOutput(snapshot.as_of, [], diag)
        if not snapshot.allow_new_entries and abs(target) > abs(held):
            return StrategyOutput(snapshot.as_of, [], diag)
        reason = "rule_rebalance" if held and target else ("rule_buy" if long else "rule_sell")
        return StrategyOutput(snapshot.as_of, [PositionTarget(sym, {sym: target}, reason)], diag)

    def on_risk(self, closed: set[str], rejected: set[str]) -> None:
        pass

    def formation_log(self) -> pd.DataFrame:
        return pd.DataFrame()

    def state(self) -> dict:
        return {"rule": self.rule.name}


class BuyAndHold(RuleStrategy):
    name = "buy_and_hold"

    def is_long(self, snapshot: MarketSnapshot) -> bool | None:
        return True


class RandomTimingStrategy(RuleStrategy):
    """Null: same machinery, state from a Markov chain with the rule's trailing switching rates."""

    name = "random_timing"

    def __init__(self, cfg: RulesConfig, seed: int = 0, lookback: int = 1260):
        super().__init__(cfg)
        self.rng = np.random.default_rng(seed)
        self.lookback = lookback
        self.current: bool | None = None

    def is_long(self, snapshot: MarketSnapshot) -> bool | None:
        px = snapshot.history(self.lookback + self.rule.long).adj_close[self.tc.symbol].dropna().to_numpy(float)
        if len(px) < self.rule.long + 20:
            return None
        s = vma_state(px, self.rule)[self.rule.long - 1:] == 1
        if self.current is None:
            self.current = bool(self.rng.random() < s.mean())
            return self.current
        here = s[:-1] == self.current
        leave = (here & (s[1:] != self.current)).sum()
        p_leave = (leave + 1) / (here.sum() + 2)
        if self.rng.random() < p_leave:
            self.current = not self.current
        return self.current
