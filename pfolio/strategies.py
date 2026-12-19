"""Portfolio construction rules. Each takes a window of past *excess* returns (T × N DataFrame,
monthly) and returns long-only weights that sum to 1.

* equal_weight – 1/N. Uses no estimates at all, so it has nothing to get wrong. DeMiguel,
  Garlappi & Uppal (2009) show it is hard to beat out of sample.
* inverse_vol – weight ∝ 1/σ_i. Ignores correlations.
* min_variance – minimises w'Σw with a Ledoit–Wolf shrunk covariance. Needs no expected returns.
* max_sharpe – tangency portfolio using *sample means*. These are notoriously noisy, so this
  is the strategy that usually disappoints out of sample.
* risk_parity – equal risk contribution: each asset adds the same w_i·(Σw)_i to the
  portfolio variance.
* hrp – Hierarchical Risk Parity (López de Prado, 2016): cluster the assets by correlation,
  then split risk top-down through the tree. Never inverts Σ.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.optimize import minimize
from scipy.spatial.distance import squareform


def ledoit_wolf(x: np.ndarray) -> np.ndarray:
    """Ledoit & Wolf (2004) shrinkage towards a scaled identity matrix."""
    x = x - x.mean(axis=0)
    t, n = x.shape
    s = x.T @ x / t
    mu = np.trace(s) / n
    target = mu * np.eye(n)
    d2 = np.sum((s - target) ** 2)
    b2 = sum(np.sum((np.outer(r, r) - s) ** 2) for r in x) / t ** 2
    shrink = min(b2, d2) / d2 if d2 > 0 else 1.0
    return shrink * target + (1 - shrink) * s


def _long_only(objective, n, x0=None):
    x0 = np.full(n, 1 / n) if x0 is None else x0
    res = minimize(objective, x0, method="SLSQP", bounds=[(0, 1)] * n,
                   constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}],
                   options={"ftol": 1e-12, "maxiter": 500})
    w = np.clip(res.x, 0, None)
    return w / w.sum()


def equal_weight(win: pd.DataFrame) -> np.ndarray:
    return np.full(win.shape[1], 1 / win.shape[1])


def inverse_vol(win: pd.DataFrame) -> np.ndarray:
    w = 1 / win.std().to_numpy()
    return w / w.sum()


def min_variance(win: pd.DataFrame) -> np.ndarray:
    cov = ledoit_wolf(win.to_numpy())
    return _long_only(lambda w: w @ cov @ w * 1e4, win.shape[1])


def max_sharpe(win: pd.DataFrame) -> np.ndarray:
    cov = ledoit_wolf(win.to_numpy())
    mu = win.mean().to_numpy()
    if mu.max() <= 0:                                   # nothing has a positive expected premium
        return min_variance(win)
    return _long_only(lambda w: -(mu @ w) / np.sqrt(w @ cov @ w), win.shape[1])


def risk_parity(win: pd.DataFrame, iters: int = 500, tol: float = 1e-10) -> np.ndarray:
    """Equal risk contribution by cyclical coordinate descent (Griveau-Billion et al., 2013).
    Solves  min ½ y'Σy − (1/n)·Σ log y_i,  whose solution, rescaled to sum 1, is the ERC portfolio."""
    cov = ledoit_wolf(win.to_numpy())
    n = len(cov)
    y = 1 / np.sqrt(np.diag(cov))
    y /= y.sum()
    b = 1 / n
    for _ in range(iters):
        prev = y.copy()
        for i in range(n):
            c = cov[i] @ y - cov[i, i] * y[i]
            y[i] = (-c + np.sqrt(c * c + 4 * cov[i, i] * b)) / (2 * cov[i, i])
        if np.max(np.abs(y - prev)) < tol:
            break
    return y / y.sum()


def hrp(win: pd.DataFrame) -> np.ndarray:
    x = win.to_numpy()
    cov = np.cov(x, rowvar=False)
    corr = np.corrcoef(x, rowvar=False)
    dist = np.sqrt(np.clip(0.5 * (1 - corr), 0, None))
    np.fill_diagonal(dist, 0)
    order = leaves_list(linkage(squareform(dist, checks=False), method="single"))
    w = np.ones(len(cov))
    clusters = [list(order)]
    while clusters:
        nxt = []
        for c in clusters:
            if len(c) < 2:
                continue
            a, b = c[: len(c) // 2], c[len(c) // 2:]
            va, vb = _cluster_var(cov, a), _cluster_var(cov, b)
            alpha = 1 - va / (va + vb)
            w[a] *= alpha
            w[b] *= 1 - alpha
            nxt += [a, b]
        clusters = nxt
    return w / w.sum()


def _cluster_var(cov, idx):
    sub = cov[np.ix_(idx, idx)]
    ivp = 1 / np.diag(sub)
    ivp /= ivp.sum()
    return ivp @ sub @ ivp


STRATEGIES = {
    "1/N": equal_weight,
    "Inverse vol": inverse_vol,
    "Min variance": min_variance,
    "Max Sharpe": max_sharpe,
    "Risk parity": risk_parity,
    "HRP": hrp,
}
