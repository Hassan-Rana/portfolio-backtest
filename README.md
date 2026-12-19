# Portfolio Construction Backtest

![backtest](https://github.com/Hassan-Rana/portfolio-backtest/actions/workflows/backtest.yml/badge.svg)

**Do portfolio optimisers beat simply splitting your money equally?**

This repo tests six long-only allocation rules on Ken French's 12 US industry portfolios. The data runs from July 1926 to October 2026, and the out-of-sample test covers 1,144 months starting in 1931.

The backtest is walk-forward:
- Each month, every rule sees only the previous 60 months of returns.
- Portfolios are rebalanced monthly.
- Weights drift between rebalances.
- Each trade costs 10 bps.

GitHub Actions downloads the data, runs the tests and the backtest, and commits the results every month.

## The rules

| Rule | Idea |
|---|---|
| **1/N** | Equal weights. Estimates nothing, so it has nothing to get wrong. |
| **Inverse vol** | Weight ∝ 1/σ. Ignores correlations. |
| **Min variance** | Minimises risk using a Ledoit–Wolf shrunk covariance. Needs no expected returns. |
| **Max Sharpe** | Mean–variance tangency portfolio built from *sample-mean* returns. |
| **Risk parity** | Each industry contributes the same share of total risk. Solved by cyclical coordinate descent. |
| **HRP** | Hierarchical Risk Parity (López de Prado, 2016). Clusters industries by correlation, then splits risk down the tree. |

## Results (after costs, 1931–2026)

| Strategy | Return p.a. | Volatility | Sharpe | Max drawdown | Turnover p.a. |
|---|---:|---:|---:|---:|---:|
| 1/N | 11.10 % | 17.92 % | 0.496 | −65.2 % | 0.28 |
| Inverse vol | 11.00 % | 17.14 % | 0.506 | −63.9 % | 0.30 |
| **Min variance** | 10.21 % | **13.56 %** | **0.548** | **−53.7 %** | 0.97 |
| Max Sharpe | 10.82 % | 18.06 % | 0.480 | −63.1 % | **2.96** |
| Risk parity | 11.02 % | 16.99 % | 0.510 | −63.8 % | 0.32 |
| HRP | 10.66 % | 16.20 % | 0.507 | −62.0 % | 1.19 |
| US market (value-weighted) | 10.69 % | 18.01 % | 0.475 | −63.5 % | — |

![wealth](results/wealth.svg)

### Is any of this better than 1/N, or just luck?

Sharpe ratio minus that of 1/N. The 95 % intervals come from a 12-month moving-block bootstrap with 2,000 resamples:

| Strategy | Difference | 95 % interval |
|---|---:|---:|
| Inverse vol | +0.010 | [−0.002, +0.025] |
| Min variance | +0.052 | [−0.039, +0.136] |
| Max Sharpe | −0.016 | [−0.123, +0.066] |
| Risk parity | +0.014 | **[+0.001, +0.031]** |
| HRP | +0.011 | [−0.018, +0.043] |

## What the results show

1. **1/N is very hard to beat.** This matches DeMiguel, Garlappi & Uppal (2009). Even over 95 years, only risk parity's advantage has an interval that excludes zero, and that advantage is tiny (+0.014).
2. **Minimum variance gives the best risk-adjusted result without forecasting any returns.** It has the highest Sharpe ratio since 1970, about a quarter less volatility, and a worst drawdown about 11 points smaller. It gets there by concentrating in telecoms (33 %) and utilities (23 %). Over a 95-year sample, its advantage is still not statistically certain.
3. **Maximum Sharpe is the worst optimiser.** Sample-mean returns are mostly noise. Acting on that noise produces ten times the turnover of 1/N and a lower Sharpe ratio. It falls furthest behind once costs rise to 50 bps (0.415 vs 0.490).
4. **The ranking is robust.** It holds with 36- or 120-month estimation windows, and with costs of 0, 10 or 50 bps.

| Setting | 1/N | Inverse vol | Min variance | Max Sharpe | Risk parity | HRP |
|---|---:|---:|---:|---:|---:|---:|
| 36-month window | 0.496 | 0.505 | 0.535 | 0.436 | 0.506 | 0.505 |
| 120-month window | 0.559 | 0.571 | 0.590 | 0.496 | 0.576 | 0.576 |
| no costs | 0.498 | 0.508 | 0.555 | 0.497 | 0.512 | 0.514 |
| 50 bps costs | 0.490 | 0.499 | 0.519 | 0.415 | 0.503 | 0.477 |

![sub-periods](results/sharpe_subperiods.svg)
![drawdowns](results/drawdowns.svg)

Full tables, including average weights per industry, are in [`results/summary.md`](results/summary.md).

## Run it

```bash
pip install -r requirements.txt
python -m pytest -q                 # 14 tests
python run_backtest.py              # downloads Ken French's data, writes results/
python run_backtest.py --synthetic  # offline smoke test on generated data
```

The tests check:
- that the backtest never sees future data
- that every rule returns long-only weights summing to 1
- that risk-parity risk contributions are equal
- that the Ledoit–Wolf covariance stays positive definite with fewer observations than assets
- that transaction costs are charged correctly
- that the CSV parser reads Ken French's files correctly

## Limitations

- **Industries, not stocks.** These are 12 already-diversified industry portfolios. With hundreds of single stocks, estimation error is far worse, and the gap between the rules would be larger.
- **Simple cost model.** Costs are a flat 10 bps per unit of turnover, with no market impact.
- **No shorting or leverage.** Every rule is long-only and unlevered. Risk parity is usually levered to a target volatility in practice.

Data: [Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html).

---
Muhammad Hassan · MSc Data Science, University of Debrecen
