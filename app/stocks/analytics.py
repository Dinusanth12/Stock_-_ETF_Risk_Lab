"""Risk and return measures for stocks and ETFs, from daily adjusted closes."""

from typing import Dict, Mapping, Optional

import numpy as np
import pandas as pd

TRADING_DAYS = 252


def daily_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Simple daily returns over the dates every ticker actually traded."""
    clean = prices.dropna()
    if len(clean) < 3:
        raise ValueError("need at least 3 days of prices common to every ticker")
    return clean.pct_change().iloc[1:]


def drawdown(returns: pd.Series) -> pd.Series:
    """Fall from the running peak, counting the starting value as a peak."""
    wealth = (1 + returns).cumprod()
    return wealth / wealth.cummax().clip(lower=1.0) - 1


def portfolio_returns(returns: pd.DataFrame, weights: Mapping[str, float]) -> pd.Series:
    """Returns of a mix rebalanced daily to the given weights (scaled to sum to 1)."""
    w = pd.Series(dict(weights), dtype=float)
    if (w < 0).any() or w.sum() <= 0:
        raise ValueError("weights must be non-negative and not all zero")
    return returns[w.index] @ (w / w.sum())


def summary(returns: pd.Series, benchmark: Optional[pd.Series] = None,
            risk_free: float = 0.0, level: float = 0.95) -> Dict[str, float]:
    """Headline numbers for one return series. VaR and CVaR are one-day losses."""
    growth = float((1 + returns).prod())
    years = len(returns) / TRADING_DAYS
    daily_rf = risk_free / TRADING_DAYS
    excess = returns - daily_rf
    std = float(returns.std())
    downside = float(np.sqrt((np.minimum(excess, 0.0) ** 2).mean()))
    cutoff = float(returns.quantile(1 - level))
    out = {
        "total_return": growth - 1,
        "cagr": growth ** (1 / years) - 1,
        "volatility": std * np.sqrt(TRADING_DAYS),
        "sharpe": float(excess.mean()) / std * np.sqrt(TRADING_DAYS) if std > 1e-12 else np.nan,
        "sortino": float(excess.mean()) / downside * np.sqrt(TRADING_DAYS) if downside > 0 else np.nan,
        "max_drawdown": float(drawdown(returns).min()),
        "var": -cutoff,
        "cvar": -float(returns[returns <= cutoff].mean()),
    }
    if benchmark is not None:
        var_b = float(benchmark.var())
        beta = float(returns.cov(benchmark)) / var_b if var_b > 0 else np.nan
        out["beta"] = beta
        out["alpha"] = (float(excess.mean()) - beta * float((benchmark - daily_rf).mean())) * TRADING_DAYS
        out["correlation"] = float(returns.corr(benchmark))
    return out


def simulate_range(returns: pd.Series, days: int = TRADING_DAYS, paths: int = 5000,
                   block: int = 21, seed: int = 7) -> pd.DataFrame:
    """Range of where 1 unit could end up, by resampling blocks of real past days.

    Blocks keep volatility clustering and fat tails that a normal model drops.
    This is a spread of the past replayed, not a forecast.
    """
    values = returns.to_numpy()
    if days < 1 or paths < 1 or not 1 <= block <= len(values):
        raise ValueError("days and paths must be positive; block must fit the history")
    rng = np.random.default_rng(seed)
    blocks = -(-days // block)
    starts = rng.integers(0, len(values) - block + 1, size=(paths, blocks))
    index = (starts[..., None] + np.arange(block)).reshape(paths, -1)[:, :days]
    wealth = np.cumprod(1 + values[index], axis=1)
    bands = np.percentile(wealth, [5, 25, 50, 75, 95], axis=0)
    return pd.DataFrame(bands.T, columns=["p5", "p25", "p50", "p75", "p95"],
                        index=pd.RangeIndex(1, days + 1, name="day"))
