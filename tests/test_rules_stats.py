"""Rules, statistics, null models and data-snooping tests on synthetic data (no network)."""

import numpy as np
import pytest

from techrules.nulls import fit_ar1, fit_garch_m, simulate_paths, to_price
from techrules.reality_check import performance_matrix, sharpe_test, snooping_test
from techrules.rules import (
    Rule,
    event_signals,
    forward_sum,
    held_signals,
    moving_average,
    positions,
    raw_signals,
    rule_family,
    vma_state,
)
from techrules.stats import log_returns_next, rule_stats, table, with_average


def price(n=3000, seed=0, drift=0.0003, vol=0.01):
    rng = np.random.default_rng(seed)
    return 100 * np.exp(np.cumsum(rng.normal(drift, vol, n)))


def test_family_is_the_preregistered_42():
    fam = rule_family()
    assert len(fam) == 42 and len({r.name for r in fam}) == 42
    assert sum(r.kind == "VMA" for r in fam) == 18 and sum(r.kind == "TRB" for r in fam) == 6
    assert Rule("VMA", 1, 50, 0.01).name == "VMA(1,50,0.01)"


def test_moving_average_and_forward_sum():
    p = np.arange(1.0, 11.0)
    ma = moving_average(p, 3)
    assert np.isnan(ma[:2]).all() and ma[2] == 2.0 and ma[-1] == 9.0
    assert np.array_equal(moving_average(p, 1), p)
    fs = forward_sum(np.ones(6), 3)
    assert list(fs[:4]) == [3, 3, 3, 3] and np.isnan(fs[4:]).all()


@pytest.mark.parametrize("rule", rule_family())
def test_no_rule_decision_uses_later_prices(rule):
    p = price(900, seed=3)
    pos = positions(p, rule)
    for cut in (300, 500, 700):
        q = p.copy()
        q[cut + 1:] *= np.exp(np.random.default_rng(cut).normal(0, 0.05, len(q) - cut - 1).cumsum())
        pos2 = positions(q, rule)
        assert np.array_equal(pos[: cut + 1], pos2[: cut + 1]), rule.name


def test_vma_band_leaves_days_unclassified():
    p = price(600, seed=1)
    wide = vma_state(p, Rule("VMA", 1, 50, 0.05))
    none = vma_state(p, Rule("VMA", 1, 50, 0.0))
    assert (wide == 0).sum() > (none == 0).sum()
    assert (none[49:] != 0).mean() > 0.99


def test_signals_inside_a_hold_are_ignored():
    sig = np.zeros(40, dtype=np.int8)
    sig[[2, 5, 12, 13, 30]] = [1, -1, 1, -1, -1]
    kept = held_signals(sig, hold=10)
    assert list(np.flatnonzero(kept)) == [2, 13, 30]


def test_trb_buys_on_a_new_high_and_fma_on_a_cross():
    p = np.r_[np.full(60, 100.0), 101.0, 102.0, np.full(20, 102.0)]
    trb = raw_signals(p, Rule("TRB", 1, 50, 0.0))
    assert trb[60] == 1 and trb[61] == 1 and trb[62] == 0
    p2 = np.r_[np.linspace(110, 100, 80), np.linspace(100, 115, 40)]
    fma = event_signals(p2, Rule("FMA", 1, 50, 0.0))
    assert (fma == 1).sum() == 1 and (fma == -1).sum() == 0


def test_stats_find_a_planted_trend_effect():
    rng = np.random.default_rng(0)
    n, r = 6000, np.zeros(6000)
    for t in range(1, n):                                    # returns follow the 50-day trend a little
        r[t] = 0.3 * r[t - 1] + rng.normal(0, 0.01)
    p = 100 * np.exp(np.cumsum(r))
    s = rule_stats(p, Rule("VMA", 1, 50, 0.0))
    assert s["mean_buy"] > s["mean_all"] > s["mean_sell"]
    assert s["t_buy_sell"] > 3
    nb, ns = s["n_buy"], s["n_sell"]
    expected = (s["mean_buy"] - s["mean_sell"]) / np.sqrt(s["sd_all"] ** 2 / nb + s["sd_all"] ** 2 / ns)
    assert s["t_buy_sell"] == pytest.approx(expected)
    tab = with_average(table(p, rule_family()[:4] + rule_family()[-2:]))
    assert {"VMA average", "TRB average"} <= set(tab["rule"])


def test_stats_on_a_random_walk_are_not_significant_on_average():
    p = price(8000, seed=11, drift=0.0)
    tab = table(p, [r for r in rule_family() if r.kind == "VMA"])
    assert abs(tab["t_buy_sell"].mean()) < 2.0


def test_sample_window_only_counts_signal_days_inside_it():
    p = price(2000, seed=2)
    full = rule_stats(p, Rule("VMA", 1, 50, 0.0))
    half = rule_stats(p, Rule("VMA", 1, 50, 0.0), start=1000)
    assert half["n_buy"] + half["n_sell"] < full["n_buy"] + full["n_sell"]
    assert half["n_all"] == 999                          # the last day has no next-day return


def test_ar1_and_garch_m_fits_recover_their_parameters():
    rng = np.random.default_rng(5)
    n = 6000
    r = np.zeros(n)
    for t in range(1, n):
        r[t] = 0.0002 + 0.15 * r[t - 1] + rng.normal(0, 0.01)
    m = fit_ar1(r)
    assert m.rho == pytest.approx(0.15, abs=0.04)
    h, e2, g = 1e-4, 1e-4, np.zeros(n)
    for t in range(n):
        h = 2e-6 + 0.08 * e2 + 0.90 * h
        e = np.sqrt(h) * rng.standard_normal()
        g[t] = 0.0003 + 2.0 * h + e
        e2 = e * e
    gm = fit_garch_m(g)
    assert gm.alpha + gm.beta == pytest.approx(0.98, abs=0.02)
    assert gm.beta == pytest.approx(0.90, abs=0.05)
    assert np.std(gm.z) == pytest.approx(1.0, abs=0.05)


def test_simulated_paths_have_the_right_shape():
    r = log_returns_next(price(1500, seed=4))[:-1]
    for model in ("random_walk", "ar1", "garch_m"):
        sims = simulate_paths(r, model, 3, seed=1)
        assert len(sims) == 3 and all(len(s) == len(r) and np.isfinite(s).all() for s in sims)
    p = to_price(np.array([0.0, np.log(2.0)]), 10.0)
    assert np.allclose(p, [10.0, 10.0, 20.0])
    with pytest.raises(ValueError):
        simulate_paths(r, "nope", 1, 0)


def test_reality_check_rejects_a_planted_edge_and_not_noise():
    rng = np.random.default_rng(9)
    n, k = 4000, 30
    y = rng.normal(0.0002, 0.01, n)
    noise_pos = rng.choice([-1.0, 0.0, 1.0], size=(n, k))
    res = snooping_test(performance_matrix(y, noise_pos), n_boot=300, seed=1)
    assert res.rc_p > 0.05 and res.nominal_p <= res.rc_p + 1e-12
    good = noise_pos.copy()
    good[:, 0] = np.sign(y) * (rng.random(n) < 0.15) + 0.0     # knows tomorrow's sign 15% of the time
    res2 = snooping_test(performance_matrix(y, good), n_boot=300, seed=1)
    assert res2.best == 0 and res2.rc_p < 0.01 and res2.spa_p < 0.01


def test_sharpe_test_runs_and_spa_is_not_above_rc_with_many_bad_rules():
    rng = np.random.default_rng(3)
    x = rng.normal(-0.0005, 0.01, (3000, 40))
    x[:, 0] = rng.normal(0.0002, 0.01, 3000)
    res = sharpe_test(x, n_boot=300, seed=2)
    assert 0.0 <= res.spa_p <= res.rc_p + 0.02
    assert res.n_rules == 40
