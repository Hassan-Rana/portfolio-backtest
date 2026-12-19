import numpy as np
import pandas as pd
import pytest

from pfolio import backtest as bt
from pfolio import french, strategies as st, synthetic


@pytest.fixture(scope="module")
def data():
    ind_txt, fac_txt = synthetic.french_files(months=240)
    ind, fac = french.parse_first_table(ind_txt), french.parse_first_table(fac_txt)
    return ind.sub(fac["RF"], axis=0), fac["RF"]


def test_parser_reads_only_first_table(data):
    ind_txt, _ = synthetic.french_files(months=240)
    df = french.parse_first_table(ind_txt)
    assert df.shape == (240, 12)                        # stops before the equal-weighted table
    assert df.index[0] == pd.Timestamp("1960-01-31")
    assert abs(df.to_numpy()).max() < 1                 # converted from percent


def test_parser_handles_daily_dates_and_missing_values():
    txt = "header text\n\n,Mkt-RF,RF\n19260701,   0.10,  0.01\n19260702, -99.99,  0.01\n\n Annual\n"
    df = french.parse_first_table(txt)
    assert list(df.index.strftime("%Y-%m-%d")) == ["1926-07-01", "1926-07-02"]
    assert np.isnan(df.iloc[1, 0]) and df.iloc[0, 0] == pytest.approx(0.001)


@pytest.mark.parametrize("name", list(st.STRATEGIES))
def test_weights_are_long_only_and_sum_to_one(data, name):
    w = st.STRATEGIES[name](data[0].iloc[:60])
    assert w.shape == (12,) and np.all(w >= -1e-12) and w.sum() == pytest.approx(1)


def test_risk_parity_equalises_risk_contributions(data):
    win = data[0].iloc[:60]
    w = st.risk_parity(win)
    cov = st.ledoit_wolf(win.to_numpy())
    rc = w * (cov @ w)
    assert rc.max() / rc.min() == pytest.approx(1, abs=1e-6)


def test_min_variance_beats_equal_weight_in_sample(data):
    win = data[0].iloc[:60]
    cov = st.ledoit_wolf(win.to_numpy())
    w, e = st.min_variance(win), st.equal_weight(win)
    assert w @ cov @ w <= e @ cov @ e


def test_ledoit_wolf_is_positive_definite():
    x = np.random.default_rng(0).normal(size=(20, 30))  # fewer observations than assets
    assert np.linalg.eigvalsh(st.ledoit_wolf(x)).min() > 0


def test_backtest_has_no_lookahead(data):
    excess, rf = data
    seen = []

    def spy(win):
        seen.append(win.index[-1])
        return st.equal_weight(win)

    res = bt.run(excess, rf, spy, window=60)
    # the weights used for month t+1 were chosen with data ending at month t
    assert all(a < b for a, b in zip(seen, res["returns"].index))


def test_costs_reduce_returns(data):
    excess, rf = data
    a = bt.run(excess, rf, st.min_variance, cost_bps=0)["returns"]
    b = bt.run(excess, rf, st.min_variance, cost_bps=50)["returns"]
    assert (b <= a + 1e-15).all() and b.sum() < a.sum()


def test_stats_on_known_series():
    idx = pd.date_range("2000-01-31", periods=24, freq="ME")
    r = pd.Series([0.10, -0.20, 0.05] + [0.0] * 21, index=idx)
    s = bt.stats(r, pd.Series(0.0, index=idx))
    assert s["max_drawdown"] == pytest.approx(-0.20)
    assert s["ann_return"] == pytest.approx((1.1 * 0.8 * 1.05) ** 0.5 - 1)
