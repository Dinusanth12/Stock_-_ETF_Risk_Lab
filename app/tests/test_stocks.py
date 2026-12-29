import numpy as np
import pandas as pd
import pytest

from app.stocks import analytics


def series(values):
    return pd.Series(values, dtype=float)


def test_daily_returns_uses_only_shared_dates():
    prices = pd.DataFrame({"A": [100, 110, 121, 133.1], "B": [np.nan, 50, 55, 55]})
    out = analytics.daily_returns(prices)
    assert len(out) == 2
    assert out["A"].tolist() == pytest.approx([0.1, 0.1])


def test_daily_returns_needs_history():
    with pytest.raises(ValueError):
        analytics.daily_returns(pd.DataFrame({"A": [1.0, 2.0]}))


def test_drawdown_counts_a_first_day_loss():
    assert analytics.drawdown(series([-0.2, 0.25, -0.5])).tolist() == pytest.approx([-0.2, 0.0, -0.5])


def test_portfolio_weights_are_scaled():
    r = pd.DataFrame({"A": [0.1], "B": [-0.1]})
    assert analytics.portfolio_returns(r, {"A": 3, "B": 1}).iloc[0] == pytest.approx(0.05)
    with pytest.raises(ValueError):
        analytics.portfolio_returns(r, {"A": 0, "B": 0})


def test_summary_of_a_steady_year():
    out = analytics.summary(series([0.001] * 252))
    assert out["cagr"] == pytest.approx(1.001 ** 252 - 1)
    assert out["max_drawdown"] == 0
    assert np.isnan(out["sharpe"]) and np.isnan(out["sortino"])


def test_beta_of_a_doubled_benchmark():
    bench = series(np.random.default_rng(1).normal(0, 0.01, 500))
    out = analytics.summary(bench * 2, bench)
    assert out["beta"] == pytest.approx(2)
    assert out["alpha"] == pytest.approx(0, abs=1e-12)
    assert out["correlation"] == pytest.approx(1)
    assert out["cvar"] >= out["var"] > 0


def test_simulated_range_is_ordered_and_repeatable():
    r = series(np.random.default_rng(2).normal(0.0004, 0.01, 600))
    a = analytics.simulate_range(r, days=100, paths=500)
    assert a.equals(analytics.simulate_range(r, days=100, paths=500))
    assert len(a) == 100
    assert (a.diff(axis=1).iloc[:, 1:] >= 0).all().all()


def test_simulated_range_rejects_short_history():
    with pytest.raises(ValueError):
        analytics.simulate_range(series([0.01] * 5), block=21)
