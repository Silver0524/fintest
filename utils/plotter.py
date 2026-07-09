import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

def generate_interactive_chart(
    ticker: str,
    modified_df: pd.DataFrame,
    standard_df: pd.DataFrame,
    modified_trades: list,
    standard_trades: list,
    output_path: str = "backtest_results.html"
):
    """
    Generates a premium, interactive Plotly visualization for the backtest.
    Includes two panels:
    1. Equity Curves comparison against Cumulative Invested Capital.
    2. Asset Price Curve with color-coded trade entry points (1x, 2x, 3x buys).
    """
    # Create subplots: 2 rows
    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        row_heights=[0.6, 0.4],
        subplot_titles=(
            "Portfolio Value & Invested Capital Over Time",
            f"{ticker} Share Price & Purchase Entry Points"
        )
    )

    # ------------------ ROW 1: EQUITY & INJECTED CAPITAL ------------------
    # Modified DCA Equity
    fig.add_trace(
        go.Scatter(
            x=modified_df.index,
            y=modified_df['Equity'],
            name="Modified DCA Portfolio Value",
            line=dict(color="#10B981", width=2.5), # Vibrant Green
            hovertemplate="Date: %{x}<br>Portfolio Value: $%{y:,.2f}<extra></extra>"
        ),
        row=1, col=1
    )

    # Standard DCA Equity
    fig.add_trace(
        go.Scatter(
            x=standard_df.index,
            y=standard_df['Equity'],
            name="Standard DCA Portfolio Value",
            line=dict(color="#3B82F6", width=2), # Cool Blue
            hovertemplate="Date: %{x}<br>Portfolio Value: $%{y:,.2f}<extra></extra>"
        ),
        row=1, col=1
    )

    # Modified DCA Invested Capital
    fig.add_trace(
        go.Scatter(
            x=modified_df.index,
            y=modified_df['TotalInjected'],
            name="Modified DCA Total Invested",
            line=dict(color="#10B981", width=1.5, dash="dash"),
            opacity=0.6,
            hovertemplate="Date: %{x}<br>Total Invested: $%{y:,.2f}<extra></extra>"
        ),
        row=1, col=1
    )

    # Standard DCA Invested Capital
    fig.add_trace(
        go.Scatter(
            x=standard_df.index,
            y=standard_df['TotalInjected'],
            name="Standard DCA Total Invested",
            line=dict(color="#3B82F6", width=1.5, dash="dash"),
            opacity=0.6,
            hovertemplate="Date: %{x}<br>Total Invested: $%{y:,.2f}<extra></extra>"
        ),
        row=1, col=1
    )

    # ------------------ ROW 2: ASSET PRICE & BUY MARKERS ------------------
    # Underlying Asset Close Price
    fig.add_trace(
        go.Scatter(
            x=modified_df.index,
            y=modified_df['Close'],
            name=f"{ticker} Price",
            line=dict(color="#9CA3AF", width=1.5), # Grey line
            hovertemplate="Date: %{x}<br>Price: $%{y:,.2f}<extra></extra>"
        ),
        row=2, col=1
    )

    # Parse buy points from Modified DCA trades
    # We want to identify the buy multiplier by checking trade values
    # Base amount is typically the smallest purchase
    if modified_trades:
        buy_costs = [t['Cost'] for t in modified_trades if t['Type'] == 'BUY']
        if buy_costs:
            base_amount = min(buy_costs)
            # Find closest date match in modified_df to place marker
            buy_dates_1x = []
            buy_prices_1x = []
            buy_dates_2x = []
            buy_prices_2x = []
            buy_dates_3x = []
            buy_prices_3x = []
            
            # Since trade prices might include slippage, let's map them to closest dates
            for trade in modified_trades:
                if trade['Type'] == 'BUY':
                    cost = trade['Cost']
                    trade_price = trade['Price']
                    # Estimate multiplier based on cost ratio to base_amount
                    ratio = cost / base_amount if base_amount > 0 else 1.0
                    
                    # We can use execution price as marker height
                    if ratio >= 2.7:  # Triple (3x)
                        buy_dates_3x.append(trade.get('Date', modified_df.index[0])) # Fallback
                        buy_prices_3x.append(trade_price)
                    elif ratio >= 1.7:  # Double (2x)
                        buy_dates_2x.append(trade.get('Date', modified_df.index[0]))
                        buy_prices_2x.append(trade_price)
                    else:  # Standard (1x)
                        buy_dates_1x.append(trade.get('Date', modified_df.index[0]))
                        buy_prices_1x.append(trade_price)
            
            # Helper to map trade dates to the DataFrame index if dates are not stored directly in trades.
            # In our Backtester run loop, let's make sure we attach the date to trades.
            # To do that, we will slightly edit the backtester run loop to record the date in the trades dictionary.
            
            # Plot 1x buys
            if buy_dates_1x:
                fig.add_trace(
                    go.Scatter(
                        x=buy_dates_1x,
                        y=buy_prices_1x,
                        mode="markers",
                        name="Buy 1x (Standard DCA)",
                        marker=dict(color="#6B7280", size=8, symbol="circle"),
                        hovertemplate="Date: %{x}<br>Buy Price: $%{y:,.2f} (1x)<extra></extra>"
                    ),
                    row=2, col=1
                )
            # Plot 2x buys
            if buy_dates_2x:
                fig.add_trace(
                    go.Scatter(
                        x=buy_dates_2x,
                        y=buy_prices_2x,
                        mode="markers",
                        name="Buy 2x (20-30% Dip)",
                        marker=dict(color="#F59E0B", size=10, symbol="triangle-up"),
                        hovertemplate="Date: %{x}<br>Buy Price: $%{y:,.2f} (2x)<extra></extra>"
                    ),
                    row=2, col=1
                )
            # Plot 3x buys
            if buy_dates_3x:
                fig.add_trace(
                    go.Scatter(
                        x=buy_dates_3x,
                        y=buy_prices_3x,
                        mode="markers",
                        name="Buy 3x (>30% Dip)",
                        marker=dict(color="#EF4444", size=12, symbol="star"),
                        hovertemplate="Date: %{x}<br>Buy Price: $%{y:,.2f} (3x)<extra></extra>"
                    ),
                    row=2, col=1
                )

    # Update theme and layout settings
    fig.update_layout(
        template="plotly_dark",
        title={
            'text': f"Backtest Results Comparison for {ticker}",
            'y': 0.95,
            'x': 0.5,
            'xanchor': 'center',
            'yanchor': 'top',
            'font': {'size': 22}
        },
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5
        ),
        margin=dict(l=50, r=50, t=120, b=50),
        hovermode="x unified"
    )

    fig.update_yaxes(title_text="Portfolio Value ($)", row=1, col=1, tickprefix="$", gridcolor="#1F2937")
    fig.update_yaxes(title_text="Stock Price ($)", row=2, col=1, tickprefix="$", gridcolor="#1F2937")
    fig.update_xaxes(gridcolor="#1F2937")

    fig.write_html(output_path)
    print(f"Interactive plotly chart saved to {output_path}")
