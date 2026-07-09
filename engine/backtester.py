import pandas as pd
import numpy as np

class BacktestEngine:
    """
    A bar-by-bar backtesting engine that simulates trading.
    Supports cash injections, fractional shares, commissions, and slippage.
    """
    def __init__(self, initial_cash=0.0, commission=0.001, slippage=0.0005, fractional=True):
        self.initial_cash = initial_cash
        self.commission = commission  # e.g., 0.1% transaction fee
        self.slippage = slippage      # e.g., 0.05% price slippage
        self.fractional = fractional  # Allow fractional shares
        self.reset()

    def reset(self):
        self.cash = self.initial_cash
        self.total_injected = self.initial_cash
        self.holdings = 0.0
        self.portfolio_value = self.initial_cash
        self.equity_curve = []
        self.trades = []  # List of dicts tracking trade history
        self.current_date = None

    def inject_cash(self, amount):
        """Inject additional capital into the account (e.g., for DCA contributions)."""
        self.cash += amount
        self.total_injected += amount

    def run(self, data: pd.DataFrame, strategy):
        """
        Runs the backtest simulation over the historical data using the strategy.
        """
        self.reset()
        strategy.init(data)
        
        # Main simulation loop (row-by-row / bar-by-bar)
        for idx in range(len(data)):
            current_time = data.index[idx]
            current_row = data.iloc[idx]
            close_price = current_row['Close']
            
            # Store current date so buy/sell can record it
            self.current_date = current_time
            
            # Execute strategy logic for this time step
            strategy.next(idx, current_row, self)
            
            # Calculate total portfolio value at close
            self.portfolio_value = self.cash + (self.holdings * close_price)
            self.equity_curve.append({
                'Date': current_time,
                'Close': close_price,
                'Equity': self.portfolio_value,
                'Cash': self.cash,
                'HoldingsCount': self.holdings,
                'HoldingsValue': self.holdings * close_price,
                'TotalInjected': self.total_injected
            })
            
        df_curve = pd.DataFrame(self.equity_curve)
        df_curve.set_index('Date', inplace=True)
        return df_curve

    def buy(self, price, quantity=None, value=None):
        """
        Places a buy order.
        If quantity is given, buys that many shares.
        If value is given, buys that amount in dollars.
        """
        execution_price = price * (1 + self.slippage)
        
        if value is not None:
            # Solve: value = quantity * execution_price * (1 + commission)
            quantity = value / (execution_price * (1 + self.commission))
            
        if quantity is None or quantity <= 0:
            return
            
        cost = quantity * execution_price
        fee = cost * self.commission
        total_cost = cost + fee
        
        if total_cost > self.cash:
            # Adjust to max possible cash
            total_cost = self.cash
            cost = total_cost / (1 + self.commission)
            quantity = cost / execution_price
            fee = total_cost - cost
            
        if quantity > 0:
            if not self.fractional:
                quantity = int(quantity)
                cost = quantity * execution_price
                fee = cost * self.commission
                total_cost = cost + fee
                if total_cost > self.cash:
                    return # Can't afford
                    
            self.cash -= total_cost
            self.holdings += quantity
            self.trades.append({
                'Date': self.current_date,
                'Type': 'BUY',
                'Price': execution_price,
                'Quantity': quantity,
                'Cost': total_cost,
                'Commission': fee
            })

    def sell(self, price, quantity=None, value=None):
        """
        Places a sell order.
        If quantity is None and value is None, sells all holdings.
        If quantity is given, sells that many shares.
        If value is given, sells that amount in dollars.
        """
        execution_price = price * (1 - self.slippage)
        
        if quantity is None and value is not None:
            quantity = value / (execution_price * (1 - self.commission))
            
        if quantity is None or quantity > self.holdings:
            quantity = self.holdings  # Sell everything
            
        if quantity > 0:
            if not self.fractional:
                quantity = int(quantity)
                
            revenue = quantity * execution_price
            fee = revenue * self.commission
            net_revenue = revenue - fee
            
            self.holdings -= quantity
            self.cash += net_revenue
            self.trades.append({
                'Date': self.current_date,
                'Type': 'SELL',
                'Price': execution_price,
                'Quantity': quantity,
                'Revenue': net_revenue,
                'Commission': fee
            })
