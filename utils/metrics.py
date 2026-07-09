import pandas as pd
import numpy as np

def calculate_performance_metrics(equity_df: pd.DataFrame, risk_free_rate: float = 0.0) -> dict:
    """
    Calculates key performance metrics for the backtest equity curve.
    Handles cash injections to calculate accurate returns and Sharpe ratio.
    """
    if equity_df.empty:
        return {}

    initial_equity = equity_df['Equity'].iloc[0]
    final_equity = equity_df['Equity'].iloc[-1]
    total_injected = equity_df['TotalInjected'].iloc[-1]
    
    # Simple Total Return
    total_return = (final_equity - total_injected) / total_injected if total_injected > 0 else 0.0
    
    # Calculate CAGR
    start_date = equity_df.index[0]
    end_date = equity_df.index[-1]
    years = (end_date - start_date).days / 365.25
    cagr = (final_equity / total_injected) ** (1 / years) - 1 if (years > 0 and total_injected > 0 and final_equity > 0) else 0.0
    
    # Calculate Daily Returns adjusted for Cash Injections
    # Daily Return = (Equity_t - CashInjected_t - Equity_t-1) / Equity_t-1
    equity = equity_df['Equity'].values
    injected = equity_df['TotalInjected'].values
    
    daily_returns = []
    for t in range(1, len(equity_df)):
        prev_equity = equity[t-1]
        curr_equity = equity[t]
        injection_t = injected[t] - injected[t-1]
        
        if prev_equity > 0:
            # Subtract the injection to isolate market performance
            ret = (curr_equity - injection_t - prev_equity) / prev_equity
        else:
            ret = 0.0
        daily_returns.append(ret)
        
    daily_returns = np.array(daily_returns)
    
    # Sharpe Ratio (daily, annualized)
    # Annualized Sharpe = (Mean Daily Return - Daily RF) / Std Daily Return * sqrt(252)
    daily_rf = risk_free_rate / 252.0
    if len(daily_returns) > 1 and np.std(daily_returns) > 0:
        mean_ret = np.mean(daily_returns)
        std_ret = np.std(daily_returns)
        sharpe_ratio = (mean_ret - daily_rf) / std_ret * np.sqrt(252)
    else:
        sharpe_ratio = 0.0
        
    # Maximum Drawdown calculation
    # Running peak of equity
    peaks = equity_df['Equity'].cummax()
    drawdowns = (peaks - equity_df['Equity']) / peaks
    max_drawdown = drawdowns.max()
    
    # Buy and Hold return of the underlying stock
    initial_price = equity_df['Close'].iloc[0]
    final_price = equity_df['Close'].iloc[-1]
    buy_and_hold_return = (final_price - initial_price) / initial_price if initial_price > 0 else 0.0

    return {
        'initial_equity': initial_equity,
        'final_portfolio_value': final_equity,
        'total_capital_injected': total_injected,
        'total_return_pct': total_return * 100,
        'cagr_pct': cagr * 100,
        'sharpe_ratio': sharpe_ratio,
        'max_drawdown_pct': max_drawdown * 100,
        'buy_and_hold_return_pct': buy_and_hold_return * 100,
        'total_days': (end_date - start_date).days
    }
