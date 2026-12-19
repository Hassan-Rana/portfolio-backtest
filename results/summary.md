# Results

Data: 1926-07-31 to 2026-10-31. Out-of-sample evaluation from 1931-07-31 (1144 months). Rolling 60-month window, monthly rebalancing, long-only, 10 bps per unit of turnover.

| Strategy | Return p.a. | Volatility | Sharpe | Max drawdown | Calmar | Turnover p.a. |
|---|---:|---:|---:|---:|---:|---:|
| 1/N | 11.10% | 17.92% | 0.496 | -65.2% | 0.170 | 0.28 |
| Inverse vol | 11.00% | 17.14% | 0.506 | -63.9% | 0.172 | 0.30 |
| Min variance | 10.21% | 13.56% | 0.548 | -53.7% | 0.190 | 0.97 |
| Max Sharpe | 10.82% | 18.06% | 0.480 | -63.1% | 0.172 | 2.96 |
| Risk parity | 11.02% | 16.99% | 0.510 | -63.8% | 0.173 | 0.32 |
| HRP | 10.66% | 16.20% | 0.507 | -62.0% | 0.172 | 1.19 |
| Market (value-weighted) | 10.69% | 18.01% | 0.475 | -63.5% | 0.168 | — |

## Sharpe ratio minus that of 1/N (moving-block bootstrap, 12-month blocks, 2000 resamples)

| Strategy | Difference | 95 % interval | Share of resamples ≤ 0 |
|---|---:|---:|---:|
| Inverse vol | +0.010 | [-0.002, +0.025] | 0.054 |
| Min variance | +0.052 | [-0.039, +0.136] | 0.131 |
| Max Sharpe | -0.016 | [-0.123, +0.066] | 0.713 |
| Risk parity | +0.014 | [+0.001, +0.031] | 0.019 |
| HRP | +0.011 | [-0.018, +0.043] | 0.233 |
| Market (value-weighted) | -0.022 | [-0.065, +0.013] | 0.889 |

## Sharpe ratio by sub-period

| Strategy | until 1969 | 1970–1999 | 2000 onwards |
|---|---:|---:|---:|
| 1/N | 0.506 | 0.476 | 0.527 |
| Inverse vol | 0.511 | 0.488 | 0.543 |
| Min variance | 0.530 | 0.550 | 0.583 |
| Max Sharpe | 0.532 | 0.386 | 0.516 |
| Risk parity | 0.513 | 0.495 | 0.552 |
| HRP | 0.504 | 0.510 | 0.536 |
| Market (value-weighted) | 0.487 | 0.470 | 0.474 |

## Robustness: Sharpe ratio under other settings (same evaluation period)

| Setting | 1/N | Inverse vol | Min variance | Max Sharpe | Risk parity | HRP |
|---|---:|---:|---:|---:|---:|---:|
| window 36m, cost 10 bps | 0.496 | 0.505 | 0.535 | 0.436 | 0.506 | 0.505 |
| window 120m, cost 10 bps | 0.559 | 0.571 | 0.590 | 0.496 | 0.576 | 0.576 |
| window 60m, cost 0 bps | 0.498 | 0.508 | 0.555 | 0.497 | 0.512 | 0.514 |
| window 60m, cost 50 bps | 0.490 | 0.499 | 0.519 | 0.415 | 0.503 | 0.477 |

## Average weights over the whole evaluation

| Strategy | NoDur | Durbl | Manuf | Enrgy | Chems | BusEq | Telcm | Utils | Shops | Hlth | Money | Other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1/N | 8% | 8% | 8% | 8% | 8% | 8% | 8% | 8% | 8% | 8% | 8% | 8% |
| Inverse vol | 10% | 6% | 8% | 7% | 9% | 7% | 11% | 10% | 8% | 9% | 8% | 8% |
| Min variance | 14% | 1% | 0% | 7% | 5% | 2% | 33% | 23% | 4% | 10% | 1% | 0% |
| Max Sharpe | 12% | 6% | 1% | 14% | 6% | 10% | 15% | 12% | 6% | 11% | 4% | 2% |
| Risk parity | 10% | 7% | 7% | 9% | 8% | 7% | 12% | 11% | 8% | 9% | 7% | 7% |
| HRP | 11% | 5% | 4% | 9% | 8% | 5% | 17% | 13% | 7% | 10% | 6% | 6% |
