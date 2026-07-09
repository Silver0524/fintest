# Investment Strategy Backtesting Framework

A modular, extensible, and high-performance Python framework designed to backtest and compare investment strategies using historical stock/cryptocurrency data. 

To prevent look-ahead bias, the framework uses an event-driven, bar-by-bar simulation loop that models realistic execution parameters including fractional shares, commissions, slippage, and cash injections.

---

## 1. Directory Structure

```text
fintest/
├── .venv/                  # Python virtual environment (managed by uv)
├── data/                   # Cached historical CSV data downloaded from yfinance
├── engine/
│   ├── __init__.py
│   └── backtester.py       # Core bar-by-bar backtest simulation engine
├── strategies/
│   ├── __init__.py
│   ├── base.py             # Abstract base class for strategies
│   └── modified_dca.py     # Modified DCA (double/triple-down on dips) & Standard DCA
├── utils/
│   ├── __init__.py
│   ├── data_provider.py    # Downloads and caches ticker data
│   ├── metrics.py          # Calculates portfolio metrics (CAGR, Max Drawdown, Sharpe)
│   └── plotter.py          # Generates interactive Plotly HTML visualizations
├── tests/
│   ├── __init__.py
│   └── test_backtester.py  # Automated unit tests using pytest
├── requirements.txt        # Package dependencies
├── README.md               # Framework documentation
└── run.py                  # CLI entry point to run backtests
```

---

## 2. Core Architecture

### Event-Driven Engine (`engine/backtester.py`)
Unlike vectorized backtesters that apply operations across pandas matrices all at once (often introducing look-ahead bias), `BacktestEngine` runs a row-by-row simulation loop.
- **Cash Injections**: Supports mid-run capital deposits (essential for simulating savings/DCA workflows).
- **Fractional Shares**: Allows buying/selling partial shares to support dollar-amount investing (`value` trades).
- **Slippage**: Simulates market impact by increasing buy prices and decreasing sell prices by a percentage (`slippage`).
- **Commissions**: Simulates broker fees as a fixed percentage (`commission`) of the transaction cost.

### Strategy Interface (`strategies/base.py`)
All strategies inherit from `BaseStrategy` and implement two methods:
1. `init(self, data)`: Precalculates technical indicators (e.g. rolling averages, RSI, 52-week highs) before the loop runs.
2. `next(self, idx, current_row, engine)`: Invoked at every time step to evaluate rules and execute orders via `engine.buy()` or `engine.sell()`.

### Modified DCA Strategy (`strategies/modified_dca.py`)
This strategy executes monthly purchases on the **first trading day of each calendar month**.
- **Normal DCA**: Invests a base dollar amount (e.g., $200).
- **Modified DCA**: Computes the asset's rolling 52-week high based on Closing prices. If the asset's current price dips below the high:
  - **20% to 30% dip**: Injects and buys **2x** the base amount.
  - **>30% dip**: Injects and buys **3x** the base amount.

---

## 3. Financial Metrics & Math (`utils/metrics.py`)

When evaluating DCA strategies with continuous cash inflows, standard metrics must be adjusted to isolate investment performance from cash injection noise:

### Daily Returns (Time-Weighted Adjustment)
To calculate daily returns without distortions from deposits, we subtract the day's cash injection from the change in equity:
$$\text{Daily Return}_t = \frac{\text{Equity}_t - \text{Injection}_t - \text{Equity}_{t-1}}{\text{Equity}_{t-1}}$$

### Sharpe Ratio
Calculated using the adjusted daily returns:
$$\text{Sharpe} = \frac{\text{Mean}(\text{Daily Returns}) - \text{Daily Risk-Free Rate}}{\text{Std}(\text{Daily Returns})} \times \sqrt{252}$$

### Maximum Drawdown
Calculated on the net asset value (NAV) curve of the portfolio:
$$\text{Drawdown}_t = \frac{\text{Peak}_t - \text{Equity}_t}{\text{Peak}_t}$$
$$\text{Max Drawdown} = \max(\text{Drawdown}_t)$$

---

## 4. Setup & Installation

This project uses **[uv](https://github.com/astral-sh/uv)** for fast, reliable dependency resolution.

### 1. Initialize Virtual Environment & Install Dependencies
```sh
# Create virtual environment
python -m uv venv

# Install requirements
python -m uv pip install -r requirements.txt --python .venv
```

### 2. Run Automated Unit Tests
```sh
# Run tests using pytest
.venv\Scripts\pytest tests/
```

---

## 5. Usage

Run a backtest using the command-line interface `run.py`.

### Commands
```sh
# Run backtest for VOO with $200 base amount (defaults to 2000-01-01 to 2026-01-01)
.venv\Scripts\python run.py --ticker VOO --base-amount 200

# Run backtest for SPY with custom dates
.venv\Scripts\python run.py --ticker SPY --start 2018-01-01 --end 2025-01-01
```

### CLI Parameters
- `--ticker`: Asset symbol to backtest (e.g. `AAPL`, `SPY`, `BTC-USD`). Default is `SPY`.
- `--start`: Start date `YYYY-MM-DD`. Default is `2000-01-01`.
- `--end`: End date `YYYY-MM-DD`. Default is `2026-01-01`.
- `--base-amount`: Base monthly DCA amount. Default is `1000.0`.
- `--commission`: Transaction fee percentage. Default is `0.001` (0.1%).
- `--slippage`: Transaction price slippage. Default is `0.0005` (0.05%).
- `--output`: File path to save the Plotly HTML report. Default is `backtest_results.html`.

---

## 6. Output & Visualization

After each run, the console prints a summary table comparing the **Standard DCA** strategy vs. the **Modified DCA** strategy:

```text
============================================================
                PERFORMANCE METRICS SUMMARY
============================================================
Metric                         | Standard DCA  | Modified DCA 
------------------------------------------------------------
Total Capital Injected         | $62,400.00  | $69,200.00
Final Portfolio Value          | $345,044.47  | $415,225.56
Simple Total Return            | 452.96%      | 500.04%
Annualized Return (CAGR)       | 6.80%      | 7.14%
Max Drawdown                   | 47.52%      | 44.55%
Sharpe Ratio                   | 0.49        | 0.49
Underlying Stock Return        | 644.32%      | 644.32%
============================================================
```

It also exports a premium, interactive chart named `backtest_results.html`. Open it in any browser to interact with:
- **Portfolio Value curves** plotted directly against **Total Invested Capital**.
- **Historical stock price curves** marked with color-coded markers identifying the buy points:
  - **Grey dots**: Standard 1x buys.
  - **Orange triangles**: Double-down 2x buys (20% to 30% dips).
  - **Red stars**: Triple-down 3x buys (>30% dips).
