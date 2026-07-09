import pytest
import pandas as pd
import numpy as np
from engine.backtester import BacktestEngine
from strategies.modified_dca import ModifiedDCA
from utils.metrics import calculate_performance_metrics

def generate_mock_data():
    """Generates synthetic stock data for self-contained testing."""
    dates = pd.date_range(start="2020-01-01", periods=100, freq="D")
    # Stock price starts at 100, goes down, then recovers
    close = [100.0] * 20 + [85.0] * 20 + [75.0] * 20 + [65.0] * 20 + [110.0] * 20
    df = pd.DataFrame({"Close": close}, index=dates)
    return df

def test_backtest_engine_basic_accounting():
    """Tests basic deposit, buy, and valuation logic inside the engine."""
    engine = BacktestEngine(commission=0.0, slippage=0.0, fractional=True)
    engine.inject_cash(1000.0)
    assert engine.cash == 1000.0
    assert engine.total_injected == 1000.0
    
    # Buy 5 shares at price 100
    engine.buy(100.0, quantity=5.0)
    assert engine.holdings == 5.0
    assert engine.cash == 500.0
    
    # Sell 2 shares at price 120
    engine.sell(120.0, quantity=2.0)
    assert engine.holdings == 3.0
    assert engine.cash == 740.0

def test_backtest_engine_commission_and_slippage():
    """Tests that buy/sell executions correctly account for commission and slippage."""
    # 1% commission, 0.5% slippage
    engine = BacktestEngine(commission=0.01, slippage=0.005, fractional=True)
    engine.inject_cash(1000.0)
    
    # Slippage: Buying at 100 means execution at 100.5.
    # Commission: 1% fee on trade cost.
    # Buy 1 share: cost = 1 * 100.5 = 100.5, fee = 100.5 * 0.01 = 1.005, total = 101.505
    engine.buy(100.0, quantity=1.0)
    
    assert pytest.approx(engine.holdings) == 1.0
    assert pytest.approx(engine.cash) == 1000.0 - 101.505

def test_modified_dca_multipliers():
    """Tests that Modified DCA applies double/triple multipliers on dips correctly."""
    data = generate_mock_data()
    # Mock data Close sequence:
    # Days 0-19: 100.0 (no dip)
    # Days 20-39: 85.0 (15% dip: 1x buy)
    # Days 40-59: 75.0 (25% dip: 2x buy)
    # Days 60-79: 65.0 (35% dip: 3x buy)
    # Days 80-99: 110.0 (no dip)
    
    # Run strategy with modifiers enabled
    strategy = ModifiedDCA(base_amount=1000.0, enable_modifiers=True)
    engine = BacktestEngine(commission=0.0, slippage=0.0, fractional=True)
    
    # Run loop manually or via engine.run (mock data spans 4 calendar months)
    # January, February, March, April
    df_curve = engine.run(data, strategy)
    
    # Verify we had 4 buys (one for each calendar month)
    buys = [t for t in engine.trades if t['Type'] == 'BUY']
    assert len(buys) == 4
    
    # Month 1 (Jan 1, index 0): Price 100.0, 52w High 100.0 (Dip 0%) -> Multiplier 1x (Cost $1000)
    # Month 2 (Feb 1, index 31): Price 85.0, 52w High 100.0 (Dip 15%) -> Multiplier 1x (Cost $1000)
    # Month 3 (Mar 1, index 60): Price 65.0, 52w High 100.0 (Dip 35%) -> Multiplier 3x (Cost $3000)
    # Month 4 (Apr 1, index 91): Price 110.0, 52w High 110.0 (Dip 0%) -> Multiplier 1x (Cost $1000)
    
    costs = [b['Cost'] for b in buys]
    assert pytest.approx(costs[0]) == 1000.0
    assert pytest.approx(costs[1]) == 1000.0
    assert pytest.approx(costs[2]) == 3000.0
    assert pytest.approx(costs[3]) == 1000.0
    
    # Total Injected should be 1000 + 1000 + 3000 + 1000 = 6000
    assert engine.total_injected == 6000.0

def test_metrics_calculation():
    """Tests the correct calculation of standard metrics from the equity curve."""
    dates = pd.date_range(start="2020-01-01", periods=5, freq="D")
    equity_curve = [
        {"Close": 100.0, "Equity": 1000.0, "TotalInjected": 1000.0},
        {"Close": 102.0, "Equity": 1020.0, "TotalInjected": 1000.0},
        {"Close": 95.0, "Equity": 950.0, "TotalInjected": 1000.0},
        {"Close": 90.0, "Equity": 900.0, "TotalInjected": 1000.0},
        {"Close": 110.0, "Equity": 1100.0, "TotalInjected": 1000.0}
    ]
    df = pd.DataFrame(equity_curve, index=dates)
    
    metrics = calculate_performance_metrics(df)
    
    assert metrics['total_capital_injected'] == 1000.0
    assert metrics['final_portfolio_value'] == 1100.0
    assert metrics['total_return_pct'] == 10.0
    assert metrics['max_drawdown_pct'] == pytest.approx((1020.0 - 900.0) / 1020.0 * 100)
