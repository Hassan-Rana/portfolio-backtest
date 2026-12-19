# Portfolio Construction Backtest

![backtest](https://github.com/Hassan-Rana/portfolio-backtest/actions/workflows/backtest.yml/badge.svg)

Do clever portfolio optimisers beat simply splitting money equally? This repo answers that question with a walk-forward backtest over almost 100 years of real US data. It compares six long-only allocation rules on Ken French's 12 industry portfolios, after transaction costs.

The rules are 1/N, inverse volatility, minimum variance, maximum Sharpe, risk parity and Hierarchical Risk Parity. Minimum variance and maximum Sharpe use a Ledoit–Wolf shrunk covariance matrix.

GitHub Actions downloads the data and runs the backtest. Full results are in [`results/summary.md`](results/summary.md).

```bash
pip install -r requirements.txt
python -m pytest -q
python run_backtest.py
```

---
Muhammad Hassan · MSc Data Science, University of Debrecen
