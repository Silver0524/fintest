import pandas as pd
from strategies.base import BaseStrategy

class ModifiedDCA(BaseStrategy):
    """
    Modified Dollar Cost Averaging (DCA) Strategy.
    Invests a fixed amount (base_amount) on the first trading day of every calendar month.
    
    If 'enable_modifiers' is True:
    - If the stock dips 20% to 30% below its 52-week high, double the buy amount.
    - If the stock dips more than 30% below its 52-week high, triple the buy amount.
    
    If 'enable_modifiers' is False:
    - Standard buy-and-hold DCA (always invest the base_amount).
    """
    def init(self, data: pd.DataFrame):
        self.base_amount = self.params.get('base_amount', 1000.0)
        self.enable_modifiers = self.params.get('enable_modifiers', True)
        
        # 52-week rolling high based on Daily Close prices (approx 252 trading days)
        # Using min_periods=1 so we have a valid 52-week high from day 1 (growing window at first)
        self.high_52w = data['Close'].rolling(window=252, min_periods=1).max()
        self.last_month = None

    def next(self, idx: int, current_row: pd.Series, engine):
        current_date = current_row.name
        current_month = current_date.month
        current_year = current_date.year
        
        # Execute only on the first trading day of each calendar month
        if self.last_month != (current_year, current_month):
            self.last_month = (current_year, current_month)
            
            close_price = current_row['Close']
            high_52w_val = self.high_52w.iloc[idx]
            
            # Fallback if rolling high is somehow NaN or 0
            if pd.isna(high_52w_val) or high_52w_val <= 0:
                high_52w_val = close_price
                
            dip_pct = (high_52w_val - close_price) / high_52w_val
            
            multiplier = 1.0
            if self.enable_modifiers:
                if dip_pct >= 0.30:
                    multiplier = 3.0
                elif dip_pct >= 0.20:
                    multiplier = 2.0
            
            buy_value = self.base_amount * multiplier
            
            # Inject cash and perform order execution
            engine.inject_cash(buy_value)
            engine.buy(close_price, value=buy_value)
