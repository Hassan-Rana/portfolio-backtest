"""Walk-forward comparison of portfolio construction rules on Ken French's 12 US industry portfolios.

    python run_backtest.py              # downloads the data (cached in data/) and writes results/
    python run_backtest.py --synthetic  # smoke test on generated data, writes to results_synthetic/
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from pfolio import backtest as bt
from pfolio import french, svgplot, synthetic
from pfolio.strategies import STRATEGIES

ROOT = Path(__file__).parent
COLORS = {"1/N": "#555555", "Inverse vol": "#17a398", "Min variance": "#2a6fdb", "Max Sharpe": "#e4572e",
          "Risk parity": "#8a5cf6", "HRP": "#f2a541", "Market (value-weighted)": "#111111"}


def load(synthetic_data: bool):
    if synthetic_data:
        ind_txt, fac_txt = synthetic.french_files()
    else:
        ind_txt = french.download("12_Industry_Portfolios", ROOT / "data")
        fac_txt = french.download("F-F_Research_Data_Factors", ROOT / "data")
    ind = french.parse_first_table(ind_txt)             # value-weighted monthly returns
    fac = french.parse_first_table(fac_txt)
    ind, fac = ind.align(fac, join="inner", axis=0)
    ind = ind.dropna()
    fac = fac.loc[ind.index]
    return ind.sub(fac["RF"], axis=0), fac["RF"], fac["Mkt-RF"] + fac["RF"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--synthetic", action="store_true")
    args = ap.parse_args()
    out = ROOT / ("results_synthetic" if args.synthetic else "results")
    out.mkdir(exist_ok=True)

    excess, rf, market = load(args.synthetic)
    window, cost = 60, 10.0
    runs = {name: bt.run(excess, rf, fn, window=window, cost_bps=cost) for name, fn in STRATEGIES.items()}
    start = next(iter(runs.values()))["returns"].index
    rets = {k: v["returns"] for k, v in runs.items()}
    rets["Market (value-weighted)"] = market.loc[start]
    rfx = rf.loc[start]

    M = {"data": {"first_month": str(excess.index[0].date()), "last_month": str(excess.index[-1].date()),
                  "assets": list(excess.columns), "evaluation_start": str(start[0].date()), "months": len(start)},
         "settings": {"window_months": window, "cost_bps": cost, "rebalance": "monthly", "long_only": True}}
    M["full_period"] = {k: bt.stats(r, rfx, runs[k]["turnover"] if k in runs else None) for k, r in rets.items()}

    # Sharpe difference vs 1/N with a block bootstrap
    ex = {k: r - rfx for k, r in rets.items()}
    M["sharpe_vs_1N"] = {k: bt.sharpe_diff_bootstrap(ex[k], ex["1/N"]) for k in rets if k != "1/N"}

    # sub-periods
    periods = [(None, "1969-12-31", "until 1969"), ("1970-01-01", "1999-12-31", "1970–1999"),
               ("2000-01-01", None, "2000 onwards")]
    M["subperiods"] = {}
    for a, b, label in periods:
        sl = slice(a, b)
        if len(rfx.loc[sl]) < 36:
            continue
        M["subperiods"][label] = {k: bt.stats(r.loc[sl], rfx.loc[sl]) for k, r in rets.items()}

    # robustness: window length and costs
    M["robustness"] = {}
    for w_, c_ in [(36, 10.0), (120, 10.0), (60, 0.0), (60, 50.0)]:
        key = f"window {w_}m, cost {c_:g} bps"
        M["robustness"][key] = {}
        for name, fn in STRATEGIES.items():
            res = bt.run(excess, rf, fn, window=w_, cost_bps=c_)
            r = res["returns"].loc[start[0]:]
            M["robustness"][key][name] = bt.stats(r, rf.loc[r.index])["sharpe"]

    # last weights
    M["latest_weights"] = {k: dict(zip(excess.columns, np.round(v["weights"].iloc[-1].to_numpy(), 4)))
                           for k, v in runs.items()}
    M["avg_weights"] = {k: dict(zip(excess.columns, np.round(v["weights"].mean().to_numpy(), 4)))
                        for k, v in runs.items()}
    (out / "metrics.json").write_text(json.dumps(M, indent=2, default=float))

    # charts
    yrs = np.array([d.year + (d.month - 0.5) / 12 for d in start])
    step = max(1, len(yrs) // 400)
    wealth = {k: np.log10((1 + r).cumprod().to_numpy())[::step] for k, r in rets.items()}
    (out / "wealth.svg").write_text(svgplot.lines(
        yrs[::step], wealth, COLORS, "Growth of $1 after costs (log10 scale)", "year", "log10(wealth)", xfmt="{:.0f}"))
    dds = {k: (((1 + r).cumprod() / (1 + r).cumprod().cummax()) - 1).to_numpy()[::step]
           for k, r in rets.items() if k in ("1/N", "Min variance", "Max Sharpe", "Market (value-weighted)")}
    (out / "drawdowns.svg").write_text(svgplot.lines(
        yrs[::step], dds, COLORS, "Drawdowns from previous peak", "year", "drawdown", xfmt="{:.0f}"))
    names = list(rets)
    fp = M["full_period"]
    short = [n.replace(" (value-weighted)", "") for n in names]
    (out / "sharpe.svg").write_text(svgplot.bars(
        short, {"Sharpe ratio": [fp[n]["sharpe"] for n in names]}, {"Sharpe ratio": "#2a6fdb"},
        "Annualised Sharpe ratio after 10 bps costs, full period", "Sharpe ratio"))
    sp = M["subperiods"]
    (out / "sharpe_subperiods.svg").write_text(svgplot.bars(
        short[:-1], {p: [sp[p][n]["sharpe"] for n in names[:-1]] for p in sp},
        dict(zip(sp, ["#9bbcf0", "#2a6fdb", "#123c7a"])), "Sharpe ratio by sub-period", "Sharpe ratio"))
    write_summary(M, out)


def write_summary(M, out):
    fp = M["full_period"]
    L = ["# Results\n",
         f"Data: {M['data']['first_month']} to {M['data']['last_month']}. Out-of-sample evaluation from "
         f"{M['data']['evaluation_start']} ({M['data']['months']} months). Rolling {M['settings']['window_months']}-month "
         f"window, monthly rebalancing, long-only, {M['settings']['cost_bps']:g} bps per unit of turnover.\n",
         "| Strategy | Return p.a. | Volatility | Sharpe | Max drawdown | Calmar | Turnover p.a. |",
         "|---|---:|---:|---:|---:|---:|---:|"]
    for k, s in fp.items():
        to = f"{s['ann_turnover']:.2f}" if "ann_turnover" in s else "—"
        L.append(f"| {k} | {s['ann_return']:.2%} | {s['ann_vol']:.2%} | {s['sharpe']:.3f} | {s['max_drawdown']:.1%} | "
                 f"{s['calmar']:.3f} | {to} |")
    L += ["\n## Sharpe ratio minus that of 1/N (moving-block bootstrap, 12-month blocks, 2000 resamples)\n",
          "| Strategy | Difference | 95 % interval | Share of resamples ≤ 0 |", "|---|---:|---:|---:|"]
    for k, d in M["sharpe_vs_1N"].items():
        L.append(f"| {k} | {d['diff']:+.3f} | [{d['ci_low']:+.3f}, {d['ci_high']:+.3f}] | {d['p_le_zero']:.3f} |")
    L += ["\n## Sharpe ratio by sub-period\n", "| Strategy | " + " | ".join(M["subperiods"]) + " |",
          "|---|" + "---:|" * len(M["subperiods"])]
    for k in fp:
        L.append(f"| {k} | " + " | ".join(f"{M['subperiods'][p][k]['sharpe']:.3f}" for p in M["subperiods"]) + " |")
    L += ["\n## Robustness: Sharpe ratio under other settings (same evaluation period)\n",
          "| Setting | " + " | ".join(STRATEGIES) + " |", "|---|" + "---:|" * len(STRATEGIES)]
    for key, d in M["robustness"].items():
        L.append(f"| {key} | " + " | ".join(f"{d[n]:.3f}" for n in STRATEGIES) + " |")
    L += ["\n## Average weights over the whole evaluation\n",
          "| Strategy | " + " | ".join(M["data"]["assets"]) + " |", "|---|" + "---:|" * len(M["data"]["assets"])]
    for k, w in M["avg_weights"].items():
        L.append(f"| {k} | " + " | ".join(f"{w[a]:.0%}" for a in M["data"]["assets"]) + " |")
    (out / "summary.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
