# Stock & ETF Risk Lab

[![ci](https://github.com/Dinusanth12/enterprise-options-trading-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/Dinusanth12/enterprise-options-trading-platform/actions/workflows/ci.yml)

Pick some stocks or ETFs and weights, and see how the mix has done, how rough the ride was, how it moves against a benchmark, and the range it could land in over the next year. It is a learning and research project: nothing here connects to a broker or moves money.

## Goals

1. Answer "what am I holding and how bad can it get" for stocks and ETFs: return, volatility, worst fall, one-day VaR and CVaR, beta, alpha, correlation.
2. Use real prices or show an error. No simulated quotes.
3. Test every number against a case with a known answer.
4. Next: a comparison of rebalancing rules, and sector and factor exposure for ETF mixes.

Options are no longer the focus.

## Run it

```bash
pip install -r requirements-ci.txt streamlit plotly yfinance
streamlit run ui/stocks_app.py    # http://localhost:8501
```

## How it works

- `app/stocks/data.py` downloads adjusted closes from Yahoo Finance.
- `app/stocks/analytics.py` computes the measures. The 12-month range resamples month-long blocks of real past days, which keeps volatility clustering and fat tails. It is a spread of the past, not a forecast.

## Earlier work: options pricing

The first version priced European and American options with Black-Scholes, a binomial tree and Monte Carlo, with every Greek. That engine (`app/core/`), its REST API (`python run_backend.py`, docs at http://localhost:8000/docs) and the old dashboard (`python run_enterprise_frontend.py`, whose Risk, Portfolio, Trading and Reports tabs are mockups with sample data) are still here and tested, but not being developed.

## Tests

```bash
pip install -r requirements-ci.txt
python -m pytest -q
```

`app/tests/test_stocks.py` checks the stock measures against known answers. The option model tests check Black-Scholes against textbook values, put-call parity, the tree converging to Black-Scholes, the early-exercise premium on American puts, and the Monte Carlo estimate landing inside its error band. CI runs them on every push. `requirements-ci.txt` skips the machine learning libraries in `requirements.txt` (several GB); the tests that need them skip themselves.

## Layout

```
app/
  stocks/     price download and stock/ETF measures
  core/       option pricing models (earlier work)
  api/        option pricing REST routes (earlier work)
  tests/      tests
ui/
  stocks_app.py       the dashboard
  enterprise_app.py   the old options dashboard
start_app.py          starts the dashboard
```
