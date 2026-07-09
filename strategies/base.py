import pandas as pd

class BaseStrategy:
    """
    Abstract base class for all trading strategies.
    To write a strategy, inherit from this class and override
    the init() and next() methods.
    """
    def __init__(self, **params):
        self.params = params

    def init(self, data: pd.DataFrame):
        """
        Called once before the backtest loop starts.
        Use this to calculate technical indicators or preprocess the data.
        """
        pass

    def next(self, idx: int, current_row: pd.Series, engine):
        """
        Called on every bar/row of data.
        Use this to place buy/sell orders via the engine.
        """
        pass
