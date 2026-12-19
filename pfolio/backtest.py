"""Walk-forward backtest with weight drift and transaction costs, plus performance statistics.

At the end of each month t the strategy sees only returns up to and including t (a rolling
window of `window` months) and sets target weights for month t+1. Between rebalances the
weights drift with returns. Turnover is Σ|w_target − w_drifted|. Costs are `cost_bps` basis
points per unit of turnover, charged at the rebalance.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def run(excess: pd.DataFrame, rf: pd.Series, strategy, window: int = 60, cost_bps: float = 10.0,
        rebalance_every: int = 1) -> dict:
    """excess: monthly excess returns of the assets; rf: monthly risk-free rate (same index)."""
    total = excess.add(rf, axis=0)
    dates = excess.index
    n = excess.shape[1]
    w_drift = np.zeros(n)
    rets, turns, weights = [], [], []
    for t in range(window - 1, len(dates) - 1):
        if (t - window + 1) % rebalance_every == 0:
            target = strategy(excess.iloc[t - window + 1: t + 1])
        else:
            target = w_drift
        turnover = float(np.abs(target - w_drift).sum())
        r_assets = total.iloc[t + 1].to_numpy()
        gross = float(target @ r_assets)
        net = (1 - cost_bps / 1e4 * turnover) * (1 + gross) - 1
        rets.append(net)
        turns.append(turnover)
        weights.append(target)
        w_drift = target * (1 + r_assets) / (1 + gross)
    idx = dates[window:]
    return {"returns": pd.Series(rets, index=idx), "turnover": pd.Series(turns, index=idx),
            "weights": pd.DataFrame(weights, index=idx, columns=excess.columns)}


def stats(r: pd.Series, rf: pd.Series, turnover: pd.Series | None = None) -> dict:
    ex = r - rf.reindex(r.index)
    wealth = (1 + r).cumprod()
    dd = wealth / wealth.cummax() - 1
    years = len(r) / 12
    out = {
        "ann_return": float(wealth.iloc[-1] ** (1 / years) - 1),
        "ann_vol": float(r.std() * np.sqrt(12)),
        "sharpe": float(ex.mean() / ex.std() * np.sqrt(12)),
        "max_drawdown": float(dd.min()),
        "worst_month": float(r.min()),
    }
    out["calmar"] = out["ann_return"] / abs(out["max_drawdown"])
    if turnover is not None:
        out["ann_turnover"] = float(turnover.mean() * 12)
    return out


def sharpe_diff_bootstrap(a: pd.Series, b: pd.Series, n_boot: int = 2000, block: int = 12, seed: int = 0) -> dict:
    """Difference in annualised Sharpe ratios (a − b) with a moving-block bootstrap 95 % interval.
    Blocks of 12 months keep the volatility clustering and autocorrelation of the data."""
    x = np.column_stack([a.to_numpy(), b.to_numpy()])
    t = len(x)
    rng = np.random.default_rng(seed)
    sr = lambda m: m.mean(0) / m.std(0, ddof=1) * np.sqrt(12)  # noqa: E731
    diffs = np.empty(n_boot)
    nb = int(np.ceil(t / block))
    for i in range(n_boot):
        starts = rng.integers(0, t - block + 1, nb)
        sample = x[(starts[:, None] + np.arange(block)).ravel()[:t]]
        s = sr(sample)
        diffs[i] = s[0] - s[1]
    point = sr(x)
    return {"diff": float(point[0] - point[1]), "ci_low": float(np.quantile(diffs, 0.025)),
            "ci_high": float(np.quantile(diffs, 0.975)), "p_le_zero": float(np.mean(diffs <= 0))}
