"""Daily adjusted closes from Yahoo Finance. No simulated fallback: fake prices mislead."""

from typing import Sequence

import pandas as pd


def fetch_prices(tickers: Sequence[str], period: str = "5y") -> pd.DataFrame:
    """One column of adjusted closes per ticker; raises if any ticker has no data."""
    import yfinance as yf

    symbols = list(dict.fromkeys(t.strip().upper() for t in tickers if t.strip()))
    if not symbols:
        raise ValueError("enter at least one ticker")
    closes = yf.download(symbols, period=period, auto_adjust=True, progress=False)["Close"]
    if isinstance(closes, pd.Series):
        closes = closes.to_frame(symbols[0])
    missing = [s for s in symbols if s not in closes or closes[s].dropna().empty]
    if missing:
        raise ValueError("no price data for: " + ", ".join(missing))
    return closes[symbols]
