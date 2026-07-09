import argparse
import sys
from engine.backtester import BacktestEngine
from strategies.modified_dca import ModifiedDCA
from utils.data_provider import get_historical_data
from utils.metrics import calculate_performance_metrics
from utils.plotter import generate_interactive_chart

def main():
    parser = argparse.ArgumentParser(description="Backtest investment strategies.")
    parser.add_argument("--ticker", type=str, default="SPY", help="Ticker symbol to backtest (e.g. AAPL, SPY, BTC-USD)")
    parser.add_argument("--start", type=str, default="2000-01-01", help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end", type=str, default="2026-01-01", help="End date (YYYY-MM-DD)")
    parser.add_argument("--base-amount", type=float, default=1000.0, help="Base monthly DCA amount")
    parser.add_argument("--commission", type=float, default=0.001, help="Transaction fee (e.g., 0.001 for 0.1%%)")
    parser.add_argument("--slippage", type=float, default=0.0005, help="Slippage (e.g., 0.0005 for 0.05%%)")
    parser.add_argument("--output", type=str, default="backtest_results.html", help="Path to save HTML chart")
    
    args = parser.parse_args()
    
    print("=" * 60)
    print(f"Starting Backtest Comparison for {args.ticker}")
    print(f"Period: {args.start} to {args.end}")
    print(f"Base Monthly Investment: ${args.base_amount:,.2f}")
    print(f"Commission: {args.commission*100:.2f}%, Slippage: {args.slippage*100:.2f}%")
    print("=" * 60)
    
    # 1. Fetch data
    try:
        data = get_historical_data(args.ticker, args.start, args.end)
    except Exception as e:
        print(f"Failed to fetch data for {args.ticker}: {e}", file=sys.stderr)
        sys.exit(1)
        
    # 2. Run Modified DCA
    print("\nRunning Modified DCA Strategy (with Double/Triple multipliers on dips)...")
    mod_strategy = ModifiedDCA(base_amount=args.base_amount, enable_modifiers=True)
    mod_engine = BacktestEngine(commission=args.commission, slippage=args.slippage, fractional=True)
    mod_equity = mod_engine.run(data, mod_strategy)
    mod_metrics = calculate_performance_metrics(mod_equity)
    
    # 3. Run Standard DCA
    print("Running Standard DCA Strategy...")
    std_strategy = ModifiedDCA(base_amount=args.base_amount, enable_modifiers=False)
    std_engine = BacktestEngine(commission=args.commission, slippage=args.slippage, fractional=True)
    std_equity = std_engine.run(data, std_strategy)
    std_metrics = calculate_performance_metrics(std_equity)
    
    # 4. Print Comparison Table
    print("\n" + "=" * 60)
    print("                PERFORMANCE METRICS SUMMARY")
    print("=" * 60)
    print(f"{'Metric':<30} | {'Standard DCA':<13} | {'Modified DCA':<13}")
    print("-" * 60)
    print(f"{'Total Capital Injected':<30} | ${std_metrics.get('total_capital_injected', 0):,.2f}  | ${mod_metrics.get('total_capital_injected', 0):,.2f}")
    print(f"{'Final Portfolio Value':<30} | ${std_metrics.get('final_portfolio_value', 0):,.2f}  | ${mod_metrics.get('final_portfolio_value', 0):,.2f}")
    print(f"{'Simple Total Return':<30} | {std_metrics.get('total_return_pct', 0):,.2f}%      | {mod_metrics.get('total_return_pct', 0):,.2f}%")
    print(f"{'Annualized Return (CAGR)':<30} | {std_metrics.get('cagr_pct', 0):,.2f}%      | {mod_metrics.get('cagr_pct', 0):,.2f}%")
    print(f"{'Max Drawdown':<30} | {std_metrics.get('max_drawdown_pct', 0):,.2f}%      | {mod_metrics.get('max_drawdown_pct', 0):,.2f}%")
    print(f"{'Sharpe Ratio':<30} | {std_metrics.get('sharpe_ratio', 0):,.2f}        | {mod_metrics.get('sharpe_ratio', 0):,.2f}")
    print(f"{'Underlying Stock Return':<30} | {std_metrics.get('buy_and_hold_return_pct', 0):,.2f}%      | {mod_metrics.get('buy_and_hold_return_pct', 0):,.2f}%")
    print("=" * 60)
    
    # 5. Generate interactive plot
    print(f"\nGenerating interactive Plotly visualization...")
    generate_interactive_chart(
        ticker=args.ticker,
        modified_df=mod_equity,
        standard_df=std_equity,
        modified_trades=mod_engine.trades,
        standard_trades=std_engine.trades,
        output_path=args.output
    )
    print("=" * 60)
    print(f"SUCCESS: Backtest completed. Open {args.output} to view the interactive chart.")
    print("=" * 60)

if __name__ == "__main__":
    main()
