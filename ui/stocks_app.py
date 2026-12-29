"""Stock and ETF dashboard: how has a mix done, how rough was it, what is the range ahead."""

import sys
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.stocks import analytics  # noqa: E402
from app.stocks.data import fetch_prices  # noqa: E402

st.set_page_config(page_title="Stock & ETF Risk Lab", layout="wide")
st.title("Stock & ETF Risk Lab")

with st.sidebar:
    typed = st.text_input("Tickers", "SPY, QQQ, TLT, GLD")
    benchmark = st.text_input("Benchmark", "SPY").strip().upper()
    period = st.selectbox("History", ["1y", "3y", "5y", "10y"], index=2)
    risk_free = st.number_input("Risk-free rate (%)", 0.0, 20.0, 3.0, 0.25) / 100
    tickers = list(dict.fromkeys(t.strip().upper() for t in typed.split(",") if t.strip()))
    st.subheader("Mix weights")
    weights = {t: st.number_input(t, 0.0, 100.0, 1.0, key=f"w_{t}") for t in tickers}


@st.cache_data(ttl=3600)
def load(symbols: tuple, span: str):
    return fetch_prices(symbols, span)


try:
    prices = load(tuple(tickers + [benchmark]), period)
    returns = analytics.daily_returns(prices)
    mix = analytics.portfolio_returns(returns, weights)
except Exception as error:  # shown to the user, never replaced with made-up data
    st.error(f"Could not build the report: {error}")
    st.stop()

st.caption(f"Adjusted closes from Yahoo Finance, {returns.index[0]:%Y-%m-%d} to {returns.index[-1]:%Y-%m-%d}")

series = {"Your mix": mix, **{t: returns[t] for t in dict.fromkeys(tickers + [benchmark])}}
table = {name: analytics.summary(r, returns[benchmark], risk_free) for name, r in series.items()}
labels = {"cagr": "Yearly return", "volatility": "Volatility", "max_drawdown": "Worst fall",
          "var": "1-day VaR 95%", "cvar": "1-day CVaR 95%", "sharpe": "Sharpe",
          "sortino": "Sortino", "beta": "Beta", "correlation": "Correlation"}
percent = {"cagr", "volatility", "max_drawdown", "var", "cvar"}
st.table({name: {label: f"{row[key]:.1%}" if key in percent else f"{row[key]:.2f}"
                 for key, label in labels.items()} for name, row in table.items()})


def lines(data: dict, title: str, fmt: str):
    figure = go.Figure([go.Scatter(x=s.index, y=s, name=n) for n, s in data.items()])
    figure.update_layout(title=title, yaxis_tickformat=fmt, template="plotly_dark")
    st.plotly_chart(figure, width="stretch")


lines({n: (1 + r).cumprod() for n, r in series.items()}, "Growth of $1", "$.2f")
lines({n: analytics.drawdown(r) for n, r in series.items()}, "Fall from peak", ".0%")

st.subheader("Range for the next 12 months")
bands = analytics.simulate_range(mix)
end = bands.iloc[-1]
st.write(f"Replaying past months of your mix, $1,000 ends between "
         f"${end.p5 * 1000:,.0f} and ${end.p95 * 1000:,.0f} in 90% of runs, middle ${end.p50 * 1000:,.0f}. "
         "A spread of the past, not a forecast.")
lines({"5th": bands.p5, "Middle": bands.p50, "95th": bands.p95}, "$1 invested, by trading day", "$.2f")

st.subheader("How they move together")
st.table(returns[list(dict.fromkeys(tickers + [benchmark]))].corr().round(2))
