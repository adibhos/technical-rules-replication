"""Bootstrap null models for the rule statistics (the approach of BLL section III).

Each model is fitted to the sample's daily log returns; its residuals are resampled with replacement
to build simulated return series of the same length, which are turned into price paths starting at
the actual first price. The rule statistics are recomputed on every simulated path, and the share of
simulations whose statistic exceeds the actual one is reported (docs/preregistration.md).

* ``random_walk``  returns resampled with replacement (i.i.d.; keeps the unconditional distribution)
* ``ar1``          r_t = a + rho r_{t-1} + e_t, OLS; residuals resampled
* ``garch_m``      r_t = mu + lam * h_t + e_t,  e_t = sqrt(h_t) z_t,  h_t = w + alpha e_{t-1}^2 + beta h_{t-1}
                   (GARCH(1,1) in mean), Gaussian quasi-maximum likelihood; standardised residuals z resampled
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize


@dataclass(frozen=True)
class AR1:
    a: float
    rho: float
    resid: np.ndarray

    def simulate(self, n: int, r0: float, rng: np.random.Generator) -> np.ndarray:
        e = rng.choice(self.resid, size=n, replace=True)
        r = np.empty(n)
        prev = r0
        for t in range(n):
            prev = self.a + self.rho * prev + e[t]
            r[t] = prev
        return r


def fit_ar1(r: np.ndarray) -> AR1:
    r = np.asarray(r, dtype=float)
    x, y = r[:-1], r[1:]
    xm, ym = x.mean(), y.mean()
    rho = float(((x - xm) * (y - ym)).sum() / ((x - xm) ** 2).sum())
    a = float(ym - rho * xm)
    return AR1(a, rho, y - a - rho * x)


@dataclass(frozen=True)
class GarchM:
    mu: float
    lam: float
    omega: float
    alpha: float
    beta: float
    z: np.ndarray                 # standardised residuals
    loglik: float

    def simulate(self, n: int, rng: np.random.Generator) -> np.ndarray:
        z = rng.choice(self.z, size=n, replace=True)
        r = np.empty(n)
        h = self.omega / max(1.0 - self.alpha - self.beta, 1e-6)
        e_prev2 = h
        for t in range(n):
            h = self.omega + self.alpha * e_prev2 + self.beta * h
            e = np.sqrt(h) * z[t]
            r[t] = self.mu + self.lam * h + e
            e_prev2 = e * e
        return r


def _garch_filter(params: np.ndarray, r: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    mu, lam, omega, alpha, beta = params
    n = len(r)
    h = np.empty(n)
    e = np.empty(n)
    h_prev = r.var()
    e_prev2 = h_prev
    for t in range(n):
        ht = omega + alpha * e_prev2 + beta * h_prev
        h[t] = ht
        e[t] = r[t] - mu - lam * ht
        e_prev2, h_prev = e[t] * e[t], ht
    return h, e


def _neg_loglik(theta: np.ndarray, r: np.ndarray) -> float:
    params = _unpack(theta)
    h, e = _garch_filter(params, r)
    if not np.all(np.isfinite(h)) or (h <= 0).any():
        return 1e12
    return float(0.5 * (np.log(2 * np.pi) + np.log(h) + e * e / h).sum())


def _unpack(theta: np.ndarray) -> np.ndarray:
    """Unconstrained -> (mu, lam, omega > 0, alpha >= 0, beta >= 0, alpha + beta < 1)."""
    mu, lam, lw, a_raw, b_raw = theta
    persist = 1.0 / (1.0 + np.exp(-a_raw))                     # alpha + beta in (0, 1)
    share = 1.0 / (1.0 + np.exp(-b_raw))                       # beta's share of it
    return np.array([mu, lam, np.exp(lw), persist * (1 - share), persist * share])


def fit_garch_m(r: np.ndarray) -> GarchM:
    """Gaussian QMLE of GARCH(1,1)-M by L-BFGS from a standard starting point (pure Python filter)."""
    r = np.asarray(r, dtype=float)
    v = r.var()
    # start: persistence 0.98, beta share 0.94, omega = v * (1 - 0.98)
    theta0 = np.array([r.mean(), 0.0, np.log(v * 0.02), np.log(0.98 / 0.02), np.log(0.94 / 0.06)])
    res = minimize(_neg_loglik, theta0, args=(r,), method="L-BFGS-B")
    params = _unpack(res.x)
    h, e = _garch_filter(params, r)
    return GarchM(*map(float, params), z=e / np.sqrt(h), loglik=float(-res.fun))


def simulate_paths(r: np.ndarray, model: str, n_paths: int, seed: int, fitted=None) -> list[np.ndarray]:
    """Simulated daily log-return series of the same length as ``r``."""
    rng = np.random.default_rng(seed)
    r = np.asarray(r, dtype=float)
    n = len(r)
    if model == "random_walk":
        return [rng.choice(r, size=n, replace=True) for _ in range(n_paths)]
    if model == "ar1":
        m = fitted or fit_ar1(r)
        return [m.simulate(n, r[0], rng) for _ in range(n_paths)]
    if model == "garch_m":
        m = fitted or fit_garch_m(r)
        return [m.simulate(n, rng) for _ in range(n_paths)]
    raise ValueError(f"unknown null model {model!r}")


def to_price(r: np.ndarray, p0: float) -> np.ndarray:
    """Price path p_0, p_0 * exp(cumsum r) of length len(r) + 1."""
    return p0 * np.exp(np.concatenate([[0.0], np.cumsum(r)]))
